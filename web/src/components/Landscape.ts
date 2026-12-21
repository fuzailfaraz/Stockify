import * as T from "three";
import { terrain } from "@/lib/market";
type Sample = { key: string; position: T.Vector3; color: string };
// Blend returns only in the valleys between the stock samples. Keep all
// markers at their original world coordinates throughout the animation.
export function buildTerrain(scene: T.Scene, nodes: Sample[]) {
  const tint = nodes.map((n) => new T.Color(n.color).convertLinearToSRGB());
  const at = (x: number, z: number, out?: T.Color) => {
    let sum = 0,
      weight = 0,
      r = 0,
      g = 0,
      b = 0;
    for (let i = 0; i < nodes.length; i++) {
      const p = nodes[i].position;
      const dx = x - p.x,
        dz = z - p.z;
      const d = (dx * dx) / 1.28 + (dz * dz) / 1.58;
      const w = Math.exp(-d * 0.65);
      weight += w;
      r += w * tint[i].r;
      g += w * tint[i].g;
      b += w * tint[i].b;
      sum += Math.pow((p.y - 0.25) * w, 4);
    }
    if (out) out.setRGB(r / weight, g / weight, b / weight);
    return Math.pow(sum, 0.25);
  };
  const geo = new T.PlaneGeometry(17, 13, 204, 156);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  const pigments = new T.BufferAttribute(new Float32Array(pos.count * 3), 3);
  const c = new T.Color();
  for (let i = 0; i < pos.count; i++) {
    pos.setY(i, at(pos.getX(i), pos.getZ(i), c));
    pigments.setXYZ(i, c.r, c.g, c.b);
  }
  geo.setAttribute("pigment", pigments);
  geo.computeVertexNormals();
  const uniforms = {
    clock: { value: 0 },
    rise: { value: 1 },
    source: { value: nodes[0].position.clone() },
    accent: { value: tint[0].clone() },
    pulse: { value: 0 },
  };
  const material = new T.ShaderMaterial({
    uniforms,
    side: T.DoubleSide,
    transparent: true,
    vertexShader: `
      attribute vec3 pigment;
      varying vec3 coord, norm, tone;
      uniform float rise;
      void main(){
        coord=position; norm=normal; tone=pigment;
        vec3 p=position;
        p.y*=rise;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
      }`,
    fragmentShader: `
      varying vec3 coord, norm, tone;
      uniform float clock,pulse;
      uniform vec3 source,accent;
      void main(){
        vec2 p=coord.xz;
        float d=distance(p,source.xz);
        float height=clamp(coord.y*.26,0.,1.);
        vec2 grid=p*vec2(10.,11.);
        vec2 fw=max(fwidth(grid),vec2(.001));
        vec2 g=abs(fract(grid-.5)-.5)/fw;
        float dotfield=(1.-smoothstep(.13,1.08,length(g)))*min(1.,.45/max(fw.x,fw.y));
        float ribbons=(1.-smoothstep(.01,.93,g.y))*min(1.,.48/fw.y);
        float meridian=(1.-smoothstep(.01,.7,g.x))*min(1.,.48/fw.x);
        float crest=coord.y*5.4;
        float contour=(1.-smoothstep(.01,1.0,abs(fract(crest-.5)-.5)/max(fwidth(crest),.001)))*smoothstep(.12,1.,coord.y);
        float shine=.5+.5*cos(crest*1.2-clock*1.9);
        float light=clamp(dot(normalize(norm), normalize(vec3(-.45,.82,.4))),0.,1.);
        float rim=1.-smoothstep(.56,1.,max(abs(coord.x)/8.5,abs(coord.z)/6.5));
        float sweep=mod(d-clock*2.15+14.,14.);
        float wave=exp(-pow(abs(sweep-1.)*1.9,2.));
        float ring=exp(-abs(d-(1.-pulse)*9.)*4.)*pulse;
        float metal=.16+.55*height+.38*light;
        vec3 ink=vec3(.044,.048,.058);
        vec3 silver=vec3(.83,.82,.76);
        vec3 field=mix(silver,tone,.19+.72*smoothstep(.08,.78,height+.4*shine));
        vec3 body=field*(.065+.075*shine)*metal;
        vec3 wire=field*(ribbons*.46+meridian*.1+dotfield*.53+contour*(.24+.29*shine))*metal;
        vec3 ripple=accent*(.056+ribbons*.47+dotfield*.78)*(wave+ring*2.);
        gl_FragColor=vec4(ink+(body+wire)*(.26+.74*smoothstep(0.,.8,coord.y))+ripple,rim);
      }`,
  });
  scene.add(new T.Mesh(geo, material));
  return { at, uniforms };
}

export function orbitalPosition(symbol: string) {
  if (symbol === "KSE100") return new T.Vector3(0, 0.9, 0);
  const ordered = terrain
    .slice(1)
    .sort((a, b) => a.beta_kse100 - b.beta_kse100);
  const index = ordered.findIndex((n) => n.symbol === symbol),
    s = ordered[index];
  const a = (index / ordered.length) * Math.PI * 2;
  const radius = 2.25 + Math.sqrt(s.card.crash_prob_5d) * 3.6;
  return new T.Vector3(
    Math.sin(a) * radius,
    s.avg_ret_ann * 5,
    -Math.cos(a) * radius,
  );
}
