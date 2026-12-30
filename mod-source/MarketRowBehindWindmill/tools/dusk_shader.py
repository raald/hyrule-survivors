"""Use the game's opaque three-sampler outdoor material for carved and natural stone."""

import struct

import bfres

# Shader/ExternalBinaryString.bfres.zs. These are external keys, not string pointers.
# Use the compiled exterior variant of the opaque normal-mapped pass.
# It samples the environment at vertices like the arch does, with no
# dependency on a local light bake or a character's lighting volume.
FLAGS = {
    'ns_enable_normal_map': 0x6EFBA1BA27A80BA6,
    'o_force_outdoor': 0xD4B93B5BA14E3EEF,
}
OPTIONS = {
    'ns_texture0_sampler': (0x2FFFF7BB126DBF42, '0'),
    'ns_texture1_sampler': (0xD9671C668B280B9C, '1'),
    'ns_texture2_sampler': (0xDB33494E010EE46D, '2'),
    'ns_enable_shadow_pre_pass': (0x2AAE9ACE74758AAE, '1'),
    'ns_dynamic_depth_shadow_pcf': (0x30EA3A9692A43E90, '0'),
    'ns_enable_static_depth_shadow': (0x250756FC5E8679DC, '1'),
    'ns_texcoord0_srt': (0x3DF05CE23BDDE83E, '0'),
    'ns_normal_map_select': (0x98F9E8D9968CAEBC, '1'),
    'ns_ao_select': (0xA27883881F6A9924, '300'),
    'ns_roughness_select': (0x5B8EDF6ADDD11E41, '2'),
    'ns_roughness_channel': (0x3778B143A5588B63, '2'),
    'ns_aniso_specular_anisotropy_select': (0xC1ADE0291314DA60, '0'),
    'ns_transmission_rate_map_select': (0xB431E410C5B03A6F, '0'),
    'ns_transmission_thickness_select': (0x4095C51C5477FBFE, '0'),
    'o_material_attribute': (0x4738A7354D25A31B, '10'),
}


def masonry(data):
    """Keep only albedo, normal and roughness in the flag's dense tables."""
    f = bfres.Fres(data)
    mat = f.u64(f.model().off + 56)
    shader = f.u64(mat + 16)
    reflection = f.u64(shader)
    options = f.u64(reflection + 64)
    if f.u64(shader + 56) or f.u32(options + 4) != 33 or f.data[shader + 70] != 11:
        raise ValueError('Expected the rigid flag shader with dense options')

    def replace_table(offset, keys):
        if len(keys) > f.u32(offset + 4):
            raise ValueError('Shader dictionary exceeds donor')
        struct.pack_into('<I', f.data, offset + 4, len(keys))
        nodes = bfres.resdic_build([name.encode() for name in keys])
        for i, node in enumerate(nodes):
            struct.pack_into('<iHH', f.data, offset + 8 + 16 * i, *node)
        for i, key in enumerate(keys.values()):
            struct.pack_into('<Q', f.data, offset + 32 + 16 * i, key)

    replace_table(options, {**FLAGS, **{k: v for k, (v, _) in OPTIONS.items()}})
    struct.pack_into('<HH', f.data, shader + 70, len(FLAGS), len(FLAGS) + len(OPTIONS))
    struct.pack_into('<Q', f.data, f.u64(shader + 40), (1 << len(FLAGS)) - 1)
    for i, (_, value) in enumerate(OPTIONS.values()):
        struct.pack_into('<Q', f.data, f.u64(shader + 48) + i * 8, f.add_string(value))

    # The first three slots are already bound by skiff_model. Keep the
    # reflection, material and dense assignment counts in sync. The
    # existing pointer arrays retain their allocated space and relocations.
    for offset, prefix in ((f.u64(reflection + 56), ['_a0', '_n0', '_r0']),
                           (f.u64(mat + 56), ['_a0', '_n0', '_rgh0'])):
        names, _ = f.read_dict(offset)
        if names[:3] != prefix or len(names) != 6:
            raise ValueError('Unexpected rigid material samplers')
        replace_table(offset, {name: f.add_string(name) for name in prefix})
    if f.data[shader + 69] != 6 or f.data[mat + 162 : mat + 164] != bytes([6, 6]):
        raise ValueError('Unexpected rigid sampler counts')
    f.data[shader + 69] = f.data[mat + 162] = f.data[mat + 163] = 3
    for i, old, new in ((11, 'both', 'front'), (12, 'mask', 'opaque'), (16, 'true', 'false')):
        offset = f.u64(mat + 64) + struct.unpack_from('<H', f.data, f.u64(mat + 80) + 2 * i)[0]
        if f.string(f.u64(offset)) != old:
            raise ValueError('Unexpected rigid render state')
        struct.pack_into('<Q', f.data, offset, f.add_string(new))
    return f.build()
