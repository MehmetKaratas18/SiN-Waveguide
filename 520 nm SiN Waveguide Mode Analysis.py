import gdsfactory as gf
import gplugins.tidy3d as gt
import tidy3d as td
from tidy3d.plugins.mode import ModeSolver
import tidy3d.plugins.mode.web as mode_web  
import kfactory as kf
import cspdk.sin200  # Cornerstone SiN 200nm PDK

original_copy_polar = kf.kcell.DPort.copy_polar

def configured_copy_polar(self, *args, **kwargs):
    if 'angle' in kwargs:
        kwargs['orientation'] = kwargs.pop('angle')
    return original_copy_polar(self, *args, **kwargs)

kf.kcell.DPort.copy_polar = configured_copy_polar

cspdk.sin200.PDK.activate()
c = gf.components.straight(length=5.0, width=0.35, cross_section="xs_n520")

aktif_layer_stack = gf.get_active_pdk().layer_stack
c3d = gt.Tidy3DComponent(
    component=c,
    layer_stack=aktif_layer_stack
)


center_frequency = 5.765e14 
wavelength = 0.52      

# 3. FDTD Kutusu Parametreleri
mesh_cfg = td.GridSpec.auto(
    min_steps_per_wvl=20, 
    wavelength=wavelength 
) 
boundary_spec = td.BoundarySpec.all_sides(boundary=td.PML())
z_center = 0.0

sio2_ref = 1.46
sio2_medium = td.Medium(permittivity=sio2_ref**2) 

sim = c3d.get_simulation(
    grid_spec=mesh_cfg,
    center_z=z_center,
    sim_size_z=3.0, 
    boundary_spec=boundary_spec
)

substrat = td.Structure(
    geometry=td.Box(
        center=(0, 0, -1.5), 
        size=(td.inf, td.inf, 3.0)
    ),
    medium=sio2_medium,
    name="sio2_substrat"
)

new_structures = list(sim.structures) + [substrat]
sim = sim.copy(update={"structures": tuple(new_structures)})

# MOde solver
port_o1 = c.ports["o1"]
try:
    x_pos, y_pos = port_o1.dcenter 
except AttributeError:
    x_pos, y_pos = port_o1.center

mode_plane = td.Box(
    center=(x_pos + 0.1, 0, z_center), 
    size=(0, 3.0, 3.0)         
)

mode_spec = td.ModeSpec(
    num_modes=4,
    target_neff=2.0 
)

mode_solver = ModeSolver(
    simulation=sim,
    plane=mode_plane,
    mode_spec=mode_spec,
    freqs=[center_frequency]
)

mode_data = mode_web.run(mode_solver, task_name="sin_strip_mode_520nm")
