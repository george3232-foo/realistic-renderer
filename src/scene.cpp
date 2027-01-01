#include "scene.hpp"
#include "thames.hpp"
#include <cgltf.h>
#include <meshoptimizer.h>
#include <mikktspace.h>
#include <stb_image.h>
namespace rr {
static Vertex &corner(const SMikkTSpaceContext *ctx, int f, int v) {
    return static_cast<vector<Vertex> *>(ctx->m_pUserData)->at(f * 3 + v);
}
static void tangents(Mesh &mesh) {
    vector<Vertex> v;
    v.reserve(mesh.indices.size());
    for (auto i : mesh.indices)
        v.push_back(mesh.vertices[i]);
    SMikkTSpaceInterface callbacks{};
    callbacks.m_getNumFaces = [](const SMikkTSpaceContext *c) {
        return int(static_cast<vector<Vertex> *>(c->m_pUserData)->size() / 3);
    };
    callbacks.m_getNumVerticesOfFace = [](const SMikkTSpaceContext *, int) { return 3; };
    callbacks.m_getPosition = [](const SMikkTSpaceContext *c, float *o, int f, int i) {
        std::copy_n(&corner(c, f, i).p.x, 3, o);
    };
    callbacks.m_getNormal = [](const SMikkTSpaceContext *c, float *o, int f, int i) {
        std::copy_n(&corner(c, f, i).n.x, 3, o);
    };
    callbacks.m_getTexCoord = [](const SMikkTSpaceContext *c, float *o, int f, int i) {
        std::copy_n(&corner(c, f, i).uv.x, 2, o);
    };
    callbacks.m_setTSpaceBasic = [](const SMikkTSpaceContext *c, const float *t, float sign, int f,
                                    int i) { corner(c, f, i).t = {t[0], t[1], t[2], sign}; };
    SMikkTSpaceContext ctx{&callbacks, &v};
    require(genTangSpaceDefault(&ctx) != 0, "MikkTSpace failed");
    vector<unsigned> remap(v.size());
    auto n = meshopt_generateVertexRemap(remap.data(), nullptr, v.size(), v.data(), v.size(),
                                         sizeof(Vertex));
    mesh.vertices.resize(n);
    meshopt_remapVertexBuffer(mesh.vertices.data(), v.data(), v.size(), sizeof(Vertex), remap.data());
    mesh.indices = std::move(remap);
}
static Mesh primitive(const cgltf_primitive &p, string name, int material, Scene &sc) {
    require(p.type == cgltf_primitive_type_triangles && !p.targets_count &&
                !p.has_draco_mesh_compression,
            "rigid triangles only");
    Mesh mesh;
    mesh.name = name;
    if (sc.thames)
        thames::classify(mesh);
    mesh.material = material;
    auto attribute = [&](cgltf_attribute_type kind, int channel = 0) {
        for (size_t i = 0; i < p.attributes_count; ++i) {
            auto &a = p.attributes[i];
            if (a.type == kind && a.index == channel)
                return a.data;
        }
        return (cgltf_accessor *)nullptr;
    };
    auto pos = attribute(cgltf_attribute_type_position),
         normal = attribute(cgltf_attribute_type_normal), uv = attribute(cgltf_attribute_type_texcoord),
         lm = attribute(cgltf_attribute_type_texcoord, 1),
         tan = attribute(cgltf_attribute_type_tangent), col = attribute(cgltf_attribute_type_color);
    require(pos && normal && pos->count < 5000000, "positions and normals required");
    mesh.vertices.resize(pos->count);
    for (size_t i = 0; i < pos->count; ++i) {
        auto &v = mesh.vertices[i];
        auto read = [&](const cgltf_accessor *a, float *out, int n) {
            if (!a)
                return;
            require(!a->is_sparse && i < a->count && int(cgltf_num_components(a->type)) == n &&
                        cgltf_accessor_read_float(a, i, out, n),
                    "invalid attribute");
            for (int k = 0; k < n; k++)
                require(std::isfinite(out[k]), "non-finite vertex");
        };
        read(pos, &v.p.x, 3);
        read(normal, &v.n.x, 3);
        read(tan, &v.t.x, 4);
        read(uv, &v.uv.x, 2);
        read(lm, &v.lm.x, 2);
        read(col, &v.color.x, col && col->type == cgltf_type_vec3 ? 3 : 4);
        mesh.bounds.add(v.p);
    }
    size_t count = p.indices ? p.indices->count : pos->count;
    require(count % 3 == 0 && count < 15000000 && (!p.indices || !p.indices->is_sparse),
            "bad index stream");
    for (size_t i = 0; i < count; i += 3) {
        unsigned ids[3];
        for (int k = 0; k < 3; k++) {
            size_t j = p.indices ? cgltf_accessor_read_index(p.indices, i + k) : i + k;
            require(j < pos->count, "bad index");
            ids[k] = unsigned(j);
        }
        auto pt = [&](int k) { return mesh.vertices[ids[k]].p; };
        vec3 cross = glm::cross(pt(1) - pt(0), pt(2) - pt(0));
        if (glm::dot(cross, cross) < 1e-20f) {
            sc.degenerate++;
            continue;
        }
        mesh.indices.insert(mesh.indices.end(), ids, ids + 3);
    }
    require(!mesh.indices.empty(), "empty primitive: " + name);
    if (!tan && uv && sc.materials[material].maps[2] >= 0)
        tangents(mesh);
    auto &ind = mesh.indices;
    auto &v = mesh.vertices;
    meshopt_optimizeVertexCache(ind.data(), ind.data(), ind.size(), v.size());
    // Keep the authored rims and UV islands. Each adjacent pair of quads of a 32-side lathe
    // becomes one chord. Bound the position error in metres by the greatest sagitta.
    if (sc.court && (name == "pot_clay" || name == "pot_zellige") && v.size() % 128 == 0 &&
        ind.size() == v.size() * 3 / 2) {
        for (unsigned k = 0; k < v.size(); k += 8) {
            require(glm::distance(v[k].p, v[k + 5].p) < 1e-5f &&
                        glm::distance(v[k + 3].p, v[k + 6].p) < 1e-5f,
                    "pot topology changed");
            mesh.lod.insert(mesh.lod.end(), {k + 4, k + 1, k + 2, k + 4, k + 2, k + 7});
            for (auto j : {k, k + 3})
                mesh.error = std::max(mesh.error, glm::length(vec2(v[j].p.x, v[j].p.z)) *
                                                      (1 - std::cos(glm::radians(11.25f))));
        }
        vector<unsigned> remap(v.size());
        auto n = meshopt_optimizeVertexFetchRemap(remap.data(), ind.data(), ind.size(), v.size());
        meshopt_remapIndexBuffer(ind.data(), ind.data(), ind.size(), remap.data());
        meshopt_remapIndexBuffer(mesh.lod.data(), mesh.lod.data(), mesh.lod.size(), remap.data());
        meshopt_remapVertexBuffer(v.data(), v.data(), v.size(), sizeof(Vertex), remap.data());
        v.resize(n);
    } else
        v.resize(meshopt_optimizeVertexFetch(v.data(), ind.data(), ind.size(), v.data(), v.size(),
                                             sizeof(Vertex)));
    return mesh;
}
Scene loadScene(const fs::path &path) {
    require(fs::file_size(path) < 256 * 1024 * 1024, "GLB too large");
    auto bytes = load(path);
    cgltf_options opts{};
    cgltf_data *data = nullptr;
    require(cgltf_parse(&opts, bytes.data(), bytes.size(), &data) == cgltf_result_success,
            "cannot parse GLB " + path.string());
    std::unique_ptr<cgltf_data, decltype(&cgltf_free)> guard(data, cgltf_free);
    require(data->file_type == cgltf_file_type_glb && data->buffers_count == 1 &&
                !data->buffers[0].uri && data->extensions_required_count == 0,
            "embedded GLB without required extensions only");
    require(cgltf_load_buffers(&opts, data, nullptr) == cgltf_result_success &&
                cgltf_validate(data) == cgltf_result_success,
            "invalid glTF");
    require(data->scene && data->meshes_count && !data->skins_count && !data->animations_count,
            "a default rigid scene is required");
    Scene sc;
    sc.digest = hash(bytes);
    sc.court = fs::absolute(path).lexically_normal() ==
               fs::absolute(assets() / "canal-court.glb").lexically_normal();
    sc.thames = fs::absolute(path).lexically_normal() ==
                fs::absolute(assets() / "thames.glb").lexically_normal();
    sc.paris = fs::absolute(path).lexically_normal() ==
               fs::absolute(assets() / "paris.glb").lexically_normal();
    sc.riad =
        fs::absolute(path).lexically_normal() == fs::absolute(assets() / "riad.glb").lexically_normal();
    std::map<std::pair<cgltf_texture *, bool>, int> textures;
    auto image = [&](const cgltf_texture_view &view, bool srgb) {
        auto *t = view.texture;
        if (!t)
            return -1;
        require(!view.has_transform && view.texcoord == 0 && t->image && t->image->buffer_view,
                "requires embedded UV0 texture");
        auto key = std::make_pair(t, srgb);
        if (textures.contains(key))
            return textures[key];
        auto *b = t->image->buffer_view;
        auto *raw = cgltf_buffer_view_data(b);
        Image im{};
        int channels;
        require(raw && stbi_info_from_memory(raw, int(b->size), &im.w, &im.h, &channels) &&
                    im.w <= 8192 && im.h <= 8192,
                "invalid image header");
        std::unique_ptr<unsigned char, decltype(&stbi_image_free)> decoded(
            stbi_load_from_memory(raw, int(b->size), &im.w, &im.h, &channels, 4), stbi_image_free);
        require(bool(decoded), "bad PNG/JPEG");
        im.data.assign(decoded.get(), decoded.get() + im.w * im.h * 4);
        im.srgb = srgb;
        if (t->sampler) {
            im.s = t->sampler->wrap_s;
            im.t = t->sampler->wrap_t;
        }
        sc.images.push_back(std::move(im));
        return textures[key] = int(sc.images.size() - 1);
    };
    for (size_t i = 0; i < data->materials_count; i++) {
        const auto &m = data->materials[i];
        Material s;
        s.name = m.name ? m.name : "";
        const auto &p = m.pbr_metallic_roughness;
        if (m.has_pbr_metallic_roughness) {
            s.base = glm::make_vec4(p.base_color_factor);
            s.rough = p.roughness_factor;
            s.metal = p.metallic_factor;
        }
        s.mode = m.alpha_mode;
        s.cut = m.alpha_cutoff;
        s.two = m.double_sided;
        s.emission = glm::make_vec3(m.emissive_factor);
        s.normalScale = m.normal_texture.scale;
        s.occStrength = m.occlusion_texture.scale;
        s.maps = {image(p.base_color_texture, true), image(p.metallic_roughness_texture, false),
                  image(m.normal_texture, false), image(m.occlusion_texture, false),
                  image(m.emissive_texture, true)};
        sc.materials.push_back(s);
    }
    sc.materials.emplace_back();
    std::map<const cgltf_primitive *, int> primitiveMap;
    auto visit = [&](auto &&self, const cgltf_node &node) -> void {
        if (node.mesh) {
            mat4 matrix;
            cgltf_node_transform_world(&node, glm::value_ptr(matrix));
            require(std::abs(glm::determinant(mat3(matrix))) > 1e-10f, "singular transform");
            for (size_t i = 0; i < node.mesh->primitives_count; i++) {
                const auto &p = node.mesh->primitives[i];
                if (!primitiveMap.contains(&p)) {
                    int m =
                        p.material ? int(p.material - data->materials) : int(sc.materials.size() - 1);
                    primitiveMap[&p] = int(sc.meshes.size());
                    sc.meshes.push_back(
                        primitive(p, node.mesh->name ? node.mesh->name : "mesh", m, sc));
                }
                int id = primitiveMap.at(&p);
                auto b = sc.meshes[id].bounds.transform(matrix);
                sc.bounds.add(b);
                sc.items.push_back({matrix, id, b, sc.court && sc.meshes[id].name.starts_with("door")});
            }
        }
        for (size_t i = 0; i < node.children_count; i++)
            self(self, *node.children[i]);
    };
    for (size_t i = 0; i < data->scene->nodes_count; i++)
        visit(visit, *data->scene->nodes[i]);
    require(!sc.items.empty(), "empty scene");
    return sc;
}
} // namespace rr
