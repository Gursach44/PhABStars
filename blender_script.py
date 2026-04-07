### NOTE: this is just a copy of the actual script used to generate animations, 
# which is contained in the blender file 1_Msun/render.blend
import bpy
import bmesh
import numpy as np


G = 6.67e-8  # gravitational constant in cgs
Msun = 2.0e33  # solar mass in cgs
Rsun = 6.96e10  # solar radius in cgs


def create_star_interior_mesh(name, rotation=(0, 0, 0)):
    # add circle with one face
    bpy.ops.mesh.primitive_circle_add(
        vertices=64, 
        radius=1,
        fill_type='NGON',
        rotation=rotation,
        scale=(1., 1., 1.)
    )
    
    # add several inset layers to the face
    bpy.ops.object.mode_set(mode='EDIT')
    num_layers = 16
    for i in range(1, num_layers):
        bpy.ops.mesh.inset(thickness=1./num_layers, depth=0.0)
    bpy.ops.object.mode_set(mode='OBJECT')
    
    # assign the circle to a variable
    obj = bpy.context.object
    obj.name = name

    # collect indices of all faces with all vertices having nonpositive x or y coords
    faces_to_delete_inds = []
    mesh = obj.data
    for poly in mesh.polygons:
        xs = []
        ys = []
        for vert_index in poly.vertices:
            vert = mesh.vertices[vert_index]
            xs.append(vert.co.x)
            ys.append(vert.co.y)
        xs = np.array(xs)
        ys = np.array(ys)
        # choose the threshold condition based on name of object
        if name == "Star_comp_face":
            thresh_cond = np.all(xs <= 1e-6)
        elif name == "Star_T_face":
            thresh_cond = np.all(ys <= 1e-6)
        if thresh_cond:
            faces_to_delete_inds.append(poly.index)
            
    # delete these faces
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    to_delete = [bm.faces[i] for i in faces_to_delete_inds]
    bmesh.ops.delete(bm, geom=to_delete, context='FACES')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    # store original vertex positions
    obj["base_positions"] = [(v.co.x, v.co.y, v.co.z) for v in obj.data.vertices]

    return obj


def create_star_surface_mesh(name):
    # add a latitude-longitude (UV) sphere
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=32, 
        ring_count=16, 
        radius=1.0, 
        calc_uvs=True,
        scale=(1., 1., 1.)
    )
    
    # assign the sphere to a variable
    obj = bpy.context.object
    obj.name = name

    # collect indices of all faces with all vertices having positive x and y coords
    faces_to_delete_inds = []
    mesh = obj.data
    for poly in mesh.polygons:
        xs = []
        ys = []
        for vert_index in poly.vertices:
            vert = mesh.vertices[vert_index]
            xs.append(vert.co.x)
            ys.append(vert.co.y)
        xs = np.array(xs)
        ys = np.array(ys)
        # choose the threshold condition based on name of object
        if (np.all(xs > -1e-6)) and (np.all(ys > -1e-6)):
            faces_to_delete_inds.append(poly.index)
            
    # delete these faces
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    to_delete = [bm.faces[i] for i in faces_to_delete_inds]
    bmesh.ops.delete(bm, geom=to_delete, context='FACES')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    # store original vertex positions
    obj["base_positions"] = [(v.co.x, v.co.y, v.co.z) for v in obj.data.vertices]

    return obj


def apply_T_rho_material(obj):
    mat = bpy.data.materials.new(name="TMat")
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    nodes.clear()

    # temperature color
    temp_node = nodes.new("ShaderNodeVertexColor")
    temp_node.layer_name = "temperature"

    # density
    dens_node = nodes.new("ShaderNodeVertexColor")
    dens_node.layer_name = "density"

    # convert color to value
    rgb_to_bw = nodes.new("ShaderNodeRGBToBW")
    links.new(dens_node.outputs["Color"], rgb_to_bw.inputs["Color"])

    # scale brightness
    multiply = nodes.new("ShaderNodeMath")
    multiply.operation = 'MULTIPLY'
    multiply.inputs[1].default_value = 20  # tweak this!

    links.new(rgb_to_bw.outputs["Val"], multiply.inputs[0])

    # Emission
    emission = nodes.new("ShaderNodeEmission")
    links.new(temp_node.outputs["Color"], emission.inputs["Color"])
    links.new(multiply.outputs["Value"], emission.inputs["Strength"])

    # Output
    output = nodes.new("ShaderNodeOutputMaterial")
    links.new(emission.outputs["Emission"], output.inputs["Surface"])

    obj.data.materials.clear()
    obj.data.materials.append(mat)
    
    
def apply_comp_rho_material(obj):
    mat = bpy.data.materials.new(name="CompMat")
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    nodes.clear()

    # composition color
    comp_node = nodes.new("ShaderNodeVertexColor")
    comp_node.layer_name = "composition"

    # density
    dens_node = nodes.new("ShaderNodeVertexColor")
    dens_node.layer_name = "density"

    # convert color to value
    rgb_to_bw = nodes.new("ShaderNodeRGBToBW")
    links.new(dens_node.outputs["Color"], rgb_to_bw.inputs["Color"])

    # scale brightness
    multiply = nodes.new("ShaderNodeMath")
    multiply.operation = 'MULTIPLY'
    multiply.inputs[1].default_value = 20  # tweak this!

    links.new(rgb_to_bw.outputs["Val"], multiply.inputs[0])

    # Emission
    emission = nodes.new("ShaderNodeEmission")
    links.new(comp_node.outputs["Color"], emission.inputs["Color"])
    links.new(multiply.outputs["Value"], emission.inputs["Strength"])

    # Output
    output = nodes.new("ShaderNodeOutputMaterial")
    links.new(emission.outputs["Emission"], output.inputs["Surface"])

    obj.data.materials.clear()
    obj.data.materials.append(mat)
    
    
def apply_surface_material(obj):
    mat = bpy.data.materials.new(name="StarSurfaceMat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    # image texture from https://commons.wikimedia.org/wiki/File:Solarsystemscope_texture_8k_sun.jpg
    node_tex = nodes.new(type='ShaderNodeTexImage')
    node_tex.image = bpy.data.images.load("C:/Users/gurma/Documents/UofT/2025-2026/2. Winter/AST1410/Project/sun_texture.jpg")
    
    # node for manual color updates
    node_manual_color = nodes.new('ShaderNodeMix')
    node_manual_color.data_type = 'RGBA'
    node_manual_color.blend_type = 'MULTIPLY'
    node_manual_color.inputs[0].default_value = 1.0
    links.new(node_tex.outputs['Color'], node_manual_color.inputs[7])
    
    # temperature and density for colour and brightness
    temp_node = nodes.new("ShaderNodeVertexColor")
    temp_node.layer_name = "temperature"

    dens_node = nodes.new("ShaderNodeVertexColor")
    dens_node.layer_name = "density"

    rgb_to_bw = nodes.new("ShaderNodeRGBToBW")
    links.new(dens_node.outputs["Color"], rgb_to_bw.inputs["Color"])
    
    # multiply the density by the texture value so the texture "carves" the glow
    tex_strength_mult = nodes.new("ShaderNodeMath")
    tex_strength_mult.operation = 'MULTIPLY'

    # Convert Texture to BW to use as a strength mask
    tex_to_bw = nodes.new("ShaderNodeRGBToBW")
    links.new(node_manual_color.outputs[2], tex_to_bw.inputs["Color"])
    links.new(tex_to_bw.outputs["Val"], tex_strength_mult.inputs[0])
    links.new(rgb_to_bw.outputs["Val"], tex_strength_mult.inputs[1])

    # Final Brightness Scaler
    bright_mult = nodes.new("ShaderNodeMath")
    bright_mult.operation = 'MULTIPLY'
    bright_mult.inputs[1].default_value = 20.0
    links.new(tex_strength_mult.outputs["Value"], bright_mult.inputs[0])

    # Mix Temperature color with your Manual Color for the final hue
    color_mix = nodes.new('ShaderNodeMix')
    color_mix.data_type = 'RGBA'
    color_mix.blend_type = 'MIX' 
    links.new(temp_node.outputs["Color"], color_mix.inputs[6])
    links.new(node_manual_color.outputs[2], color_mix.inputs[7])

    emission = nodes.new("ShaderNodeEmission")
    links.new(color_mix.outputs[2], emission.inputs["Color"])
    links.new(bright_mult.outputs["Value"], emission.inputs["Strength"])

    node_output = nodes.new("ShaderNodeOutputMaterial")
    links.new(emission.outputs["Emission"], node_output.inputs["Surface"])
    
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    
    
def get_Teff_color(Teff, R, M):
    """Compute Teff-based star surface colour using https://arxiv.org/pdf/2101.06254"""
    # uses globals color_Teffs, color_log_gs, color_reds, color_greens, color_blues
    # get log_g and round Teff to nearest hundred
    log_g = np.log10(G*(M*Msun)/(R*Rsun)**2)
    # round Teff to closest indexed value (clip if needed)
    Teff_rounded = color_Teffs[np.argmin(np.abs(color_Teffs - Teff))]
    # get color data only for this Teff
    Teff_inds = np.where(color_Teffs == Teff_rounded)
    log_g_set = color_log_gs[Teff_inds]
    red_set = color_reds[Teff_inds]
    green_set = color_greens[Teff_inds]
    blue_set = color_blues[Teff_inds]
    # interpolate over log_g to get the color for this Teff, log_g combination
    red_val = np.interp(log_g, log_g_set, red_set)
    green_val = np.interp(log_g, log_g_set, green_set)
    blue_val = np.interp(log_g, log_g_set, blue_set)
    # return with alpha = 1
    return [red_val, green_val, blue_val, 1]


def update_star_T_face(obj, r, T, rho, Teff, R, M):
    mesh = obj.data
    base_positions = obj["base_positions"]


    ### COMPUTE RHO INFORMATION ###
    # rho is in log space; shift values so the minimum is 0
    rho_norm = rho - np.min(rho)
    # renormalize values to be in (0, 1]
    rho_norm = rho_norm / np.max(rho_norm)
    
    # set brightness values for emission based on this rho
    # idea: make rho range from [x, 1] where 0 < x < 1 
    # TODO: make a more robust analogue for brightness (e.g. something computed with rho)
    b_scale = 0.95  # this is 1 - x in the above; larger means more rho-dependence
    b_measure = (1 - b_scale) + b_scale * rho_norm
        
    
    ### COMPUTE TEMPERATURE INFORMATION ###
    # compute normalized temperature measure in the same way as computed for rho
    T_norm = T - np.min(T)
    T_norm = T_norm / np.max(T_norm)
    
    # set Teff-based star surface colour using https://arxiv.org/pdf/2101.06254
    c_surf_nonHDR = get_Teff_color(Teff, R, M)
    
    # scale color to improve dynamic range (and make plot prettier, really)
    # idea: make the difference from white larger (1 stays 1, <1 becomes <<1 but still >=0)
    c_scaling = (-1. / (np.min(c_surf_nonHDR) - 1))  # chosen so lowest color value goes to zero
    c_scaling = 2 * c_scaling  # but for some reason larger (some colors < 0) still gives more saturation, so double it because yay color???
    c_surf = np.array(c_surf_nonHDR)*c_scaling - (c_scaling - 1)
    c_surf[3] = 1  # keep alpha = 1
    # use white for stellar centre
    c_centre = np.array([1., 1., 1., 1.])
    
    
    ### UPDATE COLOUR AND EMISSION BRIGHTNESS FOR EACH VERTEX ###
    color_layer = mesh.color_attributes["temperature"]
    density_layer = mesh.color_attributes["density"]
    for poly in mesh.polygons:
        for loop_index in poly.loop_indices:
            vert_index = mesh.loops[loop_index].vertex_index
            x0, y0, z0 = base_positions[vert_index]
            # compute radial distance of this vertex (note one coordinate is always zero)
            r_vertex = np.sqrt(x0**2 + y0**2 + z0**2)
            
            # interpolate temperature measure
            temp = np.interp(r_vertex, r[::-1], T_norm[::-1])
            
            # interpolate color between central and surface colors
            color = tuple(temp * c_centre + (1 - temp) * c_surf)
            
            # interpolate brightness measure
            brightness = np.interp(r_vertex, r[::-1], b_measure[::-1])
            
            # update color and brightness
            color_layer.data[loop_index].color = color
            density_layer.data[loop_index].color = (brightness, brightness, brightness, 1)
        
    
    ### HARD UPDATE OBJECT TO ENSURE RENDER WITH NEW VALUES ###
    mesh.update()
    obj.data.update()
    
    
def update_star_comp_face(obj, r, X, Y, Y_base, rho, R):
    mesh = obj.data
    base_positions = obj["base_positions"]


    ### COMPUTE RHO INFORMATION ###
    # rho is in log space; shift values so the minimum is 0
    rho_norm = rho - np.min(rho)
    # renormalize values to be in (0, 1]
    rho_norm = rho_norm / np.max(rho_norm)
    
    # set brightness values for emission based on this rho
    # idea: make rho range from [x, 1] where 0 < x < 1 
    # TODO: make a more robust analogue for brightness (e.g. something computed with rho)
    b_scale = 0.95  # this is 1 - x in the above; larger means more rho-dependence
    b_measure = (1 - b_scale) + b_scale * rho_norm
        
    
    ### COMPUTE COMPOSITION INFORMATION ###
    # compute normalized composition measure between H and He only
    Y_norm = Y / (X + Y)  # just compute He contribution
    # define a ramp for Y coloring - this was computed at https://www.desmos.com/calculator/hyfzzmoneu
    activation = 1/(1+np.exp(-3.7*(Y_norm-2*Y_base)))
    Y_color_ramp = activation*(-np.exp(-Y_norm/(2*Y_base)) + 1) + (1 - activation)*(Y_norm / (2*Y_base))
    
    
    ### UPDATE COLOUR AND EMISSION BRIGHTNESS FOR EACH VERTEX ###
    color_layer = mesh.color_attributes["composition"]
    density_layer = mesh.color_attributes["density"]
    for poly in mesh.polygons:
        for loop_index in poly.loop_indices:
            vert_index = mesh.loops[loop_index].vertex_index
            x0, y0, z0 = base_positions[vert_index]
            # compute radial distance of this vertex (note one coordinate is always zero)
            r_vertex = np.sqrt(x0**2 + y0**2 + z0**2)
            
            # interpolate composition measure
            Y_measure = np.interp(r_vertex, r[::-1], Y_color_ramp[::-1])
            
            # interpolate color between H, He; full H is green, full He is purple
            color = tuple(Y_measure * np.array([1, 0, 1, 1]) + (1 - Y_measure) * np.array([0, 1, 0, 1]))
            
            # interpolate brightness measure
            brightness = np.interp(r_vertex, r[::-1], b_measure[::-1])
            
            # update color and brightness
            color_layer.data[loop_index].color = color
            density_layer.data[loop_index].color = (brightness, brightness, brightness, 1)
        
    
    ### HARD UPDATE OBJECT TO ENSURE RENDER WITH NEW VALUES ###
    mesh.update()
    obj.data.update()
    
    
def update_star_surface(obj, r, T, rho, Teff, R, M):
    mesh = obj.data
    base_positions = obj["base_positions"]


    ### COMPUTE RHO INFORMATION ###
    # rho is in log space; shift values so the minimum is 0
    rho_norm = rho - np.min(rho)
    # renormalize values to be in (0, 1]
    rho_norm = rho_norm / np.max(rho_norm)
    
    # set brightness values for emission based on this rho
    # idea: make rho range from [x, 1] where 0 < x < 1 
    # TODO: make a more robust analogue for brightness (e.g. something computed with rho)
    b_scale = 0.95  # this is 1 - x in the above; larger means more rho-dependence
    b_measure = (1 - b_scale) + b_scale * rho_norm
        
    
    ### COMPUTE TEMPERATURE INFORMATION ###
    # compute normalized temperature measure in the same way as computed for rho
    T_norm = T - np.min(T)
    T_norm = T_norm / np.max(T_norm)
    
    # set Teff-based star surface colour using https://arxiv.org/pdf/2101.06254
    c_surf_nonHDR = get_Teff_color(Teff, R, M)
    
    # scale color to improve dynamic range (and make plot prettier, really)
    # idea: make the difference from white larger (1 stays 1, <1 becomes <<1 but still >=0)
    c_scaling = (-1. / (np.min(c_surf_nonHDR) - 1))  # chosen so lowest color value goes to zero
    c_scaling = 1.5 * c_scaling  # but for some reason larger (some colors < 0) still gives more saturation, so double it because yay color???
    c_surf = np.array(c_surf_nonHDR)*c_scaling - (c_scaling - 1)
    c_surf[3] = 1  # keep alpha = 1
    
    
    ### UPDATE COLOUR AND EMISSION BRIGHTNESS FOR EACH VERTEX ###
    color_layer = mesh.color_attributes["temperature"]
    density_layer = mesh.color_attributes["density"]
    for poly in mesh.polygons:
        for loop_index in poly.loop_indices:
            vert_index = mesh.loops[loop_index].vertex_index
            # set color to surface color
            color = tuple(c_surf)
            color_layer.data[loop_index].color = color
        
    
    ### HARD UPDATE OBJECT TO ENSURE RENDER WITH NEW VALUES ###
    mesh.update()
    obj.data.update()
    

def ensure_color_layers(obj):
    mesh = obj.data
    if "temperature" not in mesh.color_attributes:
        mesh.color_attributes.new(
            name="temperature",
            type='FLOAT_COLOR',
            domain='CORNER'
        )
        
    if "density" not in mesh.color_attributes:
        mesh.color_attributes.new(
            name="density",
            type='FLOAT_COLOR',
            domain='CORNER'
        )
        
    if "composition" not in mesh.color_attributes:
        mesh.color_attributes.new(
            name="composition",
            type='FLOAT_COLOR',
            domain='CORNER'
        )
        

def load_frame(i):
    data = np.load(f"C:/Users/gurma/Documents/UofT/2025-2026/2. Winter/AST1410/Project/5_Msun/cleaned_data/frame_{i}.npy", allow_pickle=True).item()
    
    # linearize and normalize radius
    r = 10.**data["r"]
    r_norm = r / np.max(r)
    
    return data["bulk_data"], r_norm, data["T"], data["rho"], data["X"], data["Y"], data["pp"], data["cno"], data["tri_alpha"]


def frame_handler(scene):
    frame = scene.frame_current
    print(f"\n\nFrame handler running on frame {frame}.")

    # load and clean data
    try:
        bulk_data, r_norm, T, rho, X, Y, pp, cno, tri_alpha = load_frame(frame - 1)
        age = bulk_data[0]  # in yr
        Teff = 10**bulk_data[1]  # converted to K
        R = 10**bulk_data[2]  # converted to Rsun
        M = bulk_data[3]  # in Msun
    except:
        print("Could not load data for this frame.")
        return
    
    # update temperature face
    update_star_T_face(bpy.data.objects["Star_T_face"], r_norm, T, rho, Teff, R, M)
    print(f"Successfully updated temperature face for this frame.")
    
    # update composition face
    update_star_comp_face(bpy.data.objects["Star_comp_face"], r_norm, X, Y, Y_base, rho, R)
    print(f"Successfully updated composition face for this frame.")
    
    # update surface
    update_star_surface(bpy.data.objects["Star_surface"], r_norm, T, rho, Teff, R, M)
    print(f"Successfully updated surface for this frame.")
    
    # update scale of all objects
    for obj_name, base_scale in initial_scales.items():
        obj = bpy.data.objects.get(obj_name)
        obj.scale.x = base_scale[0] * R / R_init
        obj.scale.y = base_scale[0] * R / R_init
        obj.scale.z = base_scale[0] * R / R_init


# set up blender to automatically handle frame updates for animation
bpy.app.handlers.frame_change_pre.clear()
bpy.app.handlers.frame_change_pre.append(frame_handler)


### INITIALIZE STAR XZ SLICE (COMPOSITION FACE) ###
if "Star_comp_face" in bpy.data.objects:
    to_delete = bpy.data.objects.get("Star_comp_face")
    bpy.data.objects.remove(to_delete, do_unlink=True)
Star_comp_face = create_star_interior_mesh("Star_comp_face", rotation=(-np.pi/2, 0, 0))

# initialize composition-based colours
ensure_color_layers(Star_comp_face)
apply_comp_rho_material(Star_comp_face)


### INITIALIZE STAR YZ SLICE (TEMPERATURE FACE) ###
if "Star_T_face" in bpy.data.objects:
    to_delete = bpy.data.objects.get("Star_T_face")
    bpy.data.objects.remove(to_delete, do_unlink=True)
Star_T_face = create_star_interior_mesh("Star_T_face", rotation=(0, np.pi/2, 0))
# initialize temperature-based colours
ensure_color_layers(Star_T_face)
apply_T_rho_material(Star_T_face)


### INITIALIZE STAR SURFACE ###
if "Star_surface" in bpy.data.objects:
    to_delete = bpy.data.objects.get("Star_surface")
    bpy.data.objects.remove(to_delete, do_unlink=True)
Star_surface = create_star_surface_mesh("Star_surface")
# initialize texture
ensure_color_layers(Star_surface)
apply_surface_material(Star_surface)


### SET BACKGROUND TO BLACK ###
world = bpy.context.scene.world

if world is None:
    # Create a new world if one doesn't exist
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world

world.use_nodes = True
nodes = world.node_tree.nodes

# Find the Background node (it exists by default in a new world)
bg_node = nodes.get("Background")

if bg_node:
    # Set color to Black (R, G, B, Alpha)
    bg_node.inputs[0].default_value = (0, 0, 0, 1)
    # Ensure strength is at least 1.0 (or 0 for absolute darkness)
    bg_node.inputs[1].default_value = 1.0


### GLOBAL VALUES FOR NORMALIZATION ETC. ###
# TODO: probably better to do this some other way
# get baseline level of Y from first frame
bulk_data_frame_0, _, T_base, rho_base, X_base, Y_base, pp_base, cno_base, tri_alpha_base = load_frame(0)
Y_base = np.median(Y_base)

# get colour map from https://arxiv.org/pdf/2101.06254
with open("C:/Users/gurma/Documents/UofT/2025-2026/2. Winter/AST1410/Project/Z0_Teff_colors.txt", 'r') as Teff_colormap_text:
    Teff_colormap_text = Teff_colormap_text.readlines()
color_Teffs = []
color_log_gs = []
color_reds = []
color_greens = []
color_blues = []
for i, line in enumerate(Teff_colormap_text[1:]):
    line = line.split('&')
    color_Teffs.append(float(line[0]))
    color_log_gs.append(float(line[1]))
    color_colors = line[3].split(',')
    color_reds.append(float(color_colors[0]))
    color_greens.append(float(color_colors[1]))
    color_blues.append(float(color_colors[2]))
color_Teffs = np.array(color_Teffs)
color_log_gs = np.array(color_log_gs)
color_reds = np.array(color_reds)
color_greens = np.array(color_greens)
color_blues = np.array(color_blues)

# object scales and initial star radius (to reference as baseline for scaling)
initial_scales = {
    "Star_comp_face": (1., 1., 1.),
    "Star_T_face": (1., 1., 1.),
    "Star_surface": (1., 1., 1.)
}
# initial radius
R_init = 10**bulk_data_frame_0[2]  # note this isn't 1 Rsun even for 1 Msun run since it starts pre ZAMS


### RENDER VIDEO ###
# ensure camera sees far
cam = bpy.context.scene.camera

# increase the clipping end distance
cam.data.clip_end = 10000.0

# Also ensure the viewport 'View' clipping is high enough to see it while working
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        for space in area.spaces:
            if space.type == 'VIEW_3D':
                space.clip_end = 10000.0

bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = 420

render = bpy.context.scene.render
render.filepath = "C:/Users/gurma/Documents/UofT/2025-2026/2. Winter/AST1410/Project/5_Msun/animations/test_5_Msun.mp4"
render.engine = 'BLENDER_EEVEE'
#render.image_settings.file_format = 'FFMPEG'
#render.ffmpeg.format = 'MPEG4'
#render.ffmpeg.codec = 'H264'
#render.ffmpeg.constant_rate_factor = 'HIGH'
#render.ffmpeg.ffmpeg_preset = 'GOOD'

bpy.ops.render.render(animation=True, write_still=False)