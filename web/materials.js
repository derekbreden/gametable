// Real-time stand-ins for the Cycles materials, by the names in model/gametable/mat.py.
// A material that arrives with an image texture keeps it; a flat one is upgraded here.
import * as THREE from 'three';

const lin = (r, g, b) => new THREE.Color().setRGB(r, g, b, THREE.LinearSRGBColorSpace);

const NOISE = /* glsl */`
float gtHash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float gtNoise(vec3 x) {
  vec3 i = floor(x); vec3 f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(gtHash(i), gtHash(i + vec3(1,0,0)), f.x), mix(gtHash(i + vec3(0,1,0)), gtHash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(gtHash(i + vec3(0,0,1)), gtHash(i + vec3(1,0,1)), f.x), mix(gtHash(i + vec3(0,1,1)), gtHash(i + vec3(1,1,1)), f.x), f.y), f.z);
}
float gtFbm(vec3 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * gtNoise(p); p *= 2.03; a *= 0.5; } return s; }
`;

// Walnut with its grain along the object's own +X (docs/build.md), in object space so end grain
// and face grain agree. glTF turns Blender's local (x, y, z) into (x, z, -y): grain stays on x.
// Matched to the renders: in neutral light the top's median is sRGB (76, 52, 38), its darkest
// twentieth (51, 34, 25) and lightest (97, 67, 49), a faint grey-purple cast; fine dark growth
// rings 3 to 8 mm apart, broad lazy streaks of tone, a clear step from board to board, end grain
// a quarter darker, and a hand-rubbed oil finish (roughness about 0.5).
function walnut(source, mesh, figured) {
  const seed = typeof mesh.userData.gt_seed === 'number' ? mesh.userData.gt_seed : hashName(mesh.name);
  const m = new THREE.MeshPhysicalMaterial({
    name: source.name, color: 0xffffff, roughness: 0.5, metalness: 0,
    clearcoat: 0.06, clearcoatRoughness: 0.5, specularIntensity: 0.45, envMapIntensity: 0.75,
  });
  const base = figured ? lin(0.1, 0.058, 0.035) : lin(0.093, 0.054, 0.032);
  m.userData.uniforms = { gtSeed: { value: seed }, gtBase: { value: base }, gtFigure: { value: figured ? 1 : 0 } };
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, m.userData.uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vGtObj;\nvarying vec3 vGtObjN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGtObj = position;\nvGtObjN = normal;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vGtObj;\nvarying vec3 vGtObjN;\nuniform float gtSeed;\nuniform vec3 gtBase;\nuniform float gtFigure;\n${NOISE}`)
      .replace('#include <map_fragment>', `
        vec3 gp = vGtObj;
        gp.x += gtSeed * 7.0;
        // Object space after glTF's axis swap: x along the grain, y through the board's thickness,
        // z across its width. The pith lies below the board (plain-sawn) and drifts along the
        // length as a real log tapers and wanders, so the rings cross the face in long arches.
        vec2 core = vec2(-(0.05 + 0.18 * gtSeed), (fract(gtSeed * 3.7) - 0.5) * 0.16);
        core.x += 0.03 * gp.x + 0.012 * sin(gp.x * 1.7 + gtSeed * 10.0);
        core.y += 0.025 * sin(gp.x * 0.9 + gtSeed * 4.0);
        float warp = (gtFbm(vec3(gp.x * 1.1, gp.y * 4.0, gp.z * 4.0)) - 0.5) * 0.02 + gtFbm(vec3(gp.x * 6.0, gp.yz * 22.0)) * 0.0025;
        float r = length(gp.yz - core) + warp;
        float rr = r * 180.0 + 3.0 * gtFbm(vec3(r * 14.0, gtSeed * 9.0, 0.5));
        float ring = fract(rr);
        float late = smoothstep(0.7, 0.88, ring) * (1.0 - smoothstep(0.88, 1.0, ring));
        late = mix(late, 0.15, smoothstep(0.15, 0.55, fwidth(rr)));
        vec3 pq = vec3(gp.x * 40.0, gp.y * 1100.0, gp.z * 1100.0);
        float pores = mix(gtNoise(pq), 0.5, smoothstep(0.3, 1.0, length(fwidth(pq.yz))));
        float streak = gtFbm(vec3(gp.x * 1.1, gp.y * 13.0 + gtSeed * 5.0, gp.z * 13.0));
        float figure = gtFigure * (gtFbm(vec3(gp.x * 40.0, gp.yz * 6.0)) - 0.5) * 0.3;
        float board = 0.78 + 0.5 * fract(gtSeed * 13.7);
        vec3 wood = gtBase * board * (1.0 - 0.22 * late) * (0.6 + 0.9 * streak + figure) * (1.0 - 0.06 * smoothstep(0.6, 0.9, pores));
        wood *= mix(vec3(1.0), vec3(0.97, 0.96, 1.07), 0.6);
        wood *= mix(1.0, 0.75, smoothstep(0.6, 0.9, abs(normalize(vGtObjN).x)));
        diffuseColor.rgb *= wood;
      `)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\nroughnessFactor = clamp(roughnessFactor + 0.08 * (pores - 0.5) + 0.05 * late, 0.4, 0.62);`);
  };
  m.customProgramCacheKey = () => 'gt-walnut';
  return m;
}

function hashName(name) {
  let v = 2166136261;
  for (const ch of new TextEncoder().encode(name || '')) v = Math.imul(v ^ ch, 16777619) >>> 0;
  return v / 0xffffffff;
}

// Etched low-iron cover glass: only its soft reflection is drawn, added over what lies beneath.
// Lamps in the room are not drawn as hot spots on the glass: the etching spreads them out.
const NO_DIRECT = (m) => {
  const prev = m.onBeforeCompile;
  m.onBeforeCompile = (shader, r) => {
    prev?.call(m, shader, r);
    shader.fragmentShader = shader.fragmentShader.replace('#include <lights_fragment_end>',
      '#include <lights_fragment_end>\n\treflectedLight.directSpecular *= 0.0;');
  };
  return m;
};
const glassCover = () => NO_DIRECT(new THREE.MeshPhysicalMaterial({
  name: 'glass_cover', color: 0x000000, roughness: 0.3, metalness: 0, transparent: true,
  blending: THREE.AdditiveBlending, depthWrite: false, envMapIntensity: 0.6, specularIntensity: 0.5,
}));

export function upgrade(source, mesh) {
  const name = (source.name || '').replace(/\.\d+$/, '');
  const textured = !!source.map;
  if (name === 'glass_cover') return glassCover();
  if (textured) {
    if (source.isMeshStandardMaterial) source.envMapIntensity = 1.0;
    return source;
  }
  switch (name) {
    case 'walnut': return walnut(source, mesh, false);
    case 'walnut_figured': return walnut(source, mesh, true);
    case 'bronze': return new THREE.MeshPhysicalMaterial({ name, color: lin(0.36, 0.24, 0.13), metalness: 1, roughness: 0.32, clearcoat: 0.2, clearcoatRoughness: 0.4 });
    case 'steel': return new THREE.MeshStandardMaterial({ name, color: lin(0.42, 0.43, 0.45), metalness: 1, roughness: 0.42 });
    case 'ebony': return new THREE.MeshPhysicalMaterial({ name, color: lin(0.012, 0.010, 0.009), roughness: 0.35, clearcoat: 0.4 });
    case 'leather': return new THREE.MeshPhysicalMaterial({ name, color: lin(0.17, 0.085, 0.04), roughness: 0.62, sheen: 0.4, sheenColor: lin(0.3, 0.2, 0.12) });
    case 'felt': return new THREE.MeshPhysicalMaterial({ name, color: lin(0.06, 0.075, 0.06), roughness: 1, sheen: 1, sheenRoughness: 0.8, sheenColor: lin(0.15, 0.18, 0.15) });
    case 'frit_black': return new THREE.MeshPhysicalMaterial({ name, color: lin(0.004, 0.004, 0.004), roughness: 0.08, clearcoat: 1, clearcoatRoughness: 0.08 });
    case 'chair_wood': return new THREE.MeshPhysicalMaterial({ name, color: lin(0.03, 0.019, 0.013), roughness: 0.45, clearcoat: 0.15, clearcoatRoughness: 0.4 });
    case 'chair_fabric': return new THREE.MeshPhysicalMaterial({ name, color: lin(0.55, 0.47, 0.37), roughness: 0.95, sheen: 0.6, sheenRoughness: 0.7, sheenColor: lin(0.7, 0.64, 0.55) });
    case 'metal_dark': return new THREE.MeshPhysicalMaterial({ name, color: lin(0.035, 0.032, 0.03), metalness: 0.85, roughness: 0.55, clearcoat: 0.1, clearcoatRoughness: 0.6 });
    case 'leather_tooling': return new THREE.MeshPhysicalMaterial({ name, color: lin(0.42, 0.3, 0.12), metalness: 0.75, roughness: 0.6 });
    case 'housing_black': return new THREE.MeshStandardMaterial({ name, color: lin(0.015, 0.015, 0.016), roughness: 0.45, metalness: 0.2 });
    default:
      if (source.isMeshStandardMaterial) { source.envMapIntensity = 1.0; return source; }
      return source;
  }
}

// A lit screen: dark glass over an emissive canvas. Seat screens carry a micro-louver privacy
// film: the picture fades to black beyond about 30 degrees either side of straight on.
export function screenMaterial(texture, { privacy, tangent, normal }) {
  const m = new THREE.MeshPhysicalMaterial({
    name: 'screen', color: 0x000000, roughness: 0.4, metalness: 0, specularIntensity: 0.3,
    emissive: 0xffffff, emissiveIntensity: 1.0, emissiveMap: texture,
  });
  m.userData.uniforms = {
    gtTangent: { value: (tangent || new THREE.Vector3(1, 0, 0)).clone() },
    gtNormal: { value: (normal || new THREE.Vector3(0, 0, 1)).clone() },
    gtPrivacy: { value: privacy ? 1 : 0 },
  };
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, m.userData.uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vGtWorld;\nvarying vec3 vGtT;\nvarying vec3 vGtN;\nuniform vec3 gtTangent;\nuniform vec3 gtNormal;')
      .replace('#include <project_vertex>', `#include <project_vertex>
        vGtWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;
        vGtT = normalize(mat3(modelMatrix) * gtTangent);
        vGtN = normalize(mat3(modelMatrix) * gtNormal);`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vGtWorld;\nvarying vec3 vGtT;\nvarying vec3 vGtN;\nuniform float gtPrivacy;')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        {
          vec3 V = normalize(cameraPosition - vGtWorld);
          float facing = dot(V, vGtN);
          float h = abs(atan(dot(V, vGtT), max(facing, 1e-4)));
          float film = (1.0 - smoothstep(radians(24.0), radians(33.0), h)) * mix(1.0, 0.78, smoothstep(0.0, radians(24.0), h));
          float lit = step(0.0, facing) * mix(1.0, film, gtPrivacy);
          totalEmissiveRadiance *= lit;
        }`);
  };
  m.customProgramCacheKey = () => 'gt-screen';
  return NO_DIRECT(m);
}

// The object-space direction in which U grows across a mesh, and its face normal.
export function screenFrame(geometry) {
  const pos = geometry.attributes.position, uv = geometry.attributes.uv;
  const idx = geometry.index ? geometry.index.array : null;
  const at = (k) => (idx ? idx[k] : k);
  const p = [0, 1, 2].map((k) => new THREE.Vector3().fromBufferAttribute(pos, at(k)));
  const t = [0, 1, 2].map((k) => new THREE.Vector2().fromBufferAttribute(uv, at(k)));
  const e1 = p[1].clone().sub(p[0]), e2 = p[2].clone().sub(p[0]);
  const d1 = t[1].clone().sub(t[0]), d2 = t[2].clone().sub(t[0]);
  const r = 1 / (d1.x * d2.y - d2.x * d1.y || 1e-9);
  const tangent = e1.clone().multiplyScalar(d2.y).sub(e2.clone().multiplyScalar(d1.y)).multiplyScalar(r).normalize();
  let normal = e1.clone().cross(e2).normalize();
  if (geometry.attributes.normal) {
    const n0 = new THREE.Vector3().fromBufferAttribute(geometry.attributes.normal, at(0));
    if (n0.dot(normal) < 0) normal.negate();
  }
  tangent.sub(normal.clone().multiplyScalar(tangent.dot(normal))).normalize();
  return { tangent, normal };
}
