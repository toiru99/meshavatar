import { bindArm, correction } from "./arm.mjs";

const vertex = `#version 300 es
layout(location=0) in vec4 binding;
layout(location=1) in vec2 weights;
uniform vec4 project, joints;
uniform float reach, boardOffset;
uniform vec2 tap;
uniform highp int panel;
out vec2 restUV, contactUV;
out float sourceY;
void main() {
  restUV=binding.xy; contactUV=binding.zw;
  vec2 p=contactUV;
  if(panel==1 || panel==5) {
    p=mix(restUV,contactUV,reach)+joints.xy*weights.x+joints.zw*weights.y;
    // Travel follows each finger's painted axis; the wrist has zero weight.
    float bend=smoothstep(316.,332.,contactUV.y);
    vec2 axes=vec2(691.,725.)/3.582857 + (1188./3.582857-contactUV.y)*.5;
    vec2 d=(contactUV.x-axes)/4.19;
    float lift=dot(exp(-d*d),tap)*bend*2.85;
    p+=vec2(.22,-1.)*lift;
  } else if(panel==3) p.y+=boardOffset;
  sourceY=p.y;
  gl_Position=vec4(p*project.xy+project.zw,0,1);
}`;
const fragment = `#version 300 es
precision highp float;
uniform sampler2D art;
uniform highp int panel;
uniform float reach;
in vec2 restUV,contactUV;
in float sourceY;
out vec4 color;
vec4 readPanel(vec2 p,int id) {
  float y=(p.y*1254./350.-877.)/377.;
  if(y<0.||y>=1.||p.x<0.||p.x>=350.)return vec4(0);
  return texture(art,vec2(p.x/350.,(float(id)+clamp(y,.00133,.99867))*.2));
}
void main() {
  if(sourceY>349.5)discard;
  if(panel!=1 && panel!=5) {
    color=readPanel(contactUV,panel);
    if(panel==4) {
      // At contact the near cuff passes in front of the hanging lock.
      float inFront=smoothstep(296.,310.,contactUV.y)*smoothstep(.35,.67,reach);
      color.a*=1.-max(inFront*smoothstep(.46,.52,readPanel(contactUV,2).a),smoothstep(323.,328.,contactUV.y)*smoothstep(.49,.72,reach));
    }
    color.rgb*=color.a; color*=smoothstep(0.,.075,reach);return;
  }
  vec4 idle=readPanel(vec2(restUV.x,min(restUV.y,346.)),1);
  vec4 working=readPanel(contactUV,2);
  float cuff=smoothstep(345.,358.,restUV.y);
  float ink=max(smoothstep(.17,.80,reach),cuff);
  // Use one moving coverage edge for both material samples. Ordinary
  // texture crossfades would show the outer hair through an opening elbow.
  float dist=mix(idle.a,working.a,ink)-128./255.;
  float aa=max(fwidth(dist)*.55,.007);
  float alpha=smoothstep(-aa,aa,dist);
  float oldInk=(1.-ink)*smoothstep(.45,.57,idle.a);
  float newInk=ink*smoothstep(.45,.57,working.a);
  float material=newInk/max(.0001,oldInk+newInk);
  if(panel==5)alpha*=smoothstep(.27,.60,reach)*smoothstep(299.,314.,contactUV.y);
  color=vec4(mix(idle.rgb,working.rgb,material)*alpha,alpha)*smoothstep(0.,.075,reach);
}`;

function programFor(gl) {
  const program = gl.createProgram();
  try {
    for (const [type, text] of [
      [gl.VERTEX_SHADER, vertex],
      [gl.FRAGMENT_SHADER, fragment],
    ]) {
      const sh = gl.createShader(type);
      gl.shaderSource(sh, text);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
        const message = gl.getShaderInfoLog(sh);
        gl.deleteShader(sh);
        throw Error(message);
      }
      gl.attachShader(program, sh);
      gl.deleteShader(sh);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS))
      throw Error(gl.getProgramInfoLog(program));
    return program;
  } catch (err) {
    gl.deleteProgram(program);
    throw err;
  }
}

function grid(x0, x1, y0, y1, step, bind) {
  const nx = Math.ceil((x1 - x0) / step),
    ny = Math.ceil((y1 - y0) / step);
  const vertices = [],
    indices = [];
  for (let j = 0; j <= ny; j++)
    for (let i = 0; i <= nx; i++) {
      vertices.push(
        ...bind(x0 + ((x1 - x0) * i) / nx, y0 + ((y1 - y0) * j) / ny)
      );
      if (i < nx && j < ny) {
        const a = j * (nx + 1) + i,
          b = a + nx + 1;
        indices.push(a, b, a + 1, a + 1, b, b + 1);
      }
    }
  return {
    vertices: new Float32Array(vertices),
    indices: new Uint16Array(indices),
  };
}

// Draw on the portrait's existing framebuffer so the alpha hit mask includes
// the hands, the space underneath an open elbow, and the arriving keyboard.
export async function createDeskRig(canvas, url, view) {
  const image = new Image();
  image.src = url;
  await image.decode();
  if (image.width !== 1254 || image.height !== 1885)
    throw Error("Unexpected desk skin dimensions");
  const gl = canvas.getContext("webgl2");
  if (!gl) throw Error("Desk rig needs the portrait WebGL context");
  const program = programFor(gl),
    tex = gl.createTexture();
  const buffers = [],
    vaos = [];
  function destroy() {
    buffers.forEach((b) => gl.deleteBuffer(b));
    vaos.forEach((v) => gl.deleteVertexArray(v));
    gl.deleteTexture(tex);
    gl.deleteProgram(program);
  }
  try {
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const locations = Object.fromEntries(
      ["project", "joints", "reach", "boardOffset", "tap", "panel", "art"].map(
        (name) => [name, gl.getUniformLocation(program, name)]
      )
    );
    function upload(mesh) {
      const vao = gl.createVertexArray(),
        positions = gl.createBuffer(),
        triangles = gl.createBuffer();
      vaos.push(vao);
      buffers.push(positions, triangles);
      gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, positions);
      gl.bufferData(gl.ARRAY_BUFFER, mesh.vertices, gl.STATIC_DRAW);
      for (const [i, n, offset] of [
        [0, 4, 0],
        [1, 2, 16],
      ]) {
        gl.enableVertexAttribArray(i);
        gl.vertexAttribPointer(i, n, gl.FLOAT, false, 24, offset);
      }
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, triangles);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, mesh.indices, gl.STATIC_DRAW);
      gl.bindVertexArray(null);
      return () => {
        gl.bindVertexArray(vao);
        gl.drawElements(
          gl.TRIANGLES,
          mesh.indices.length,
          gl.UNSIGNED_SHORT,
          0
        );
      };
    }
    const sheet = upload(
      grid(0, 350, 244, 350, 400, (x, y) => [x, y, x, y, 0, 0])
    );
    const sleeves = [
      [0, 151],
      [171, 350],
    ].map(([l, r], i) =>
      upload(grid(l, r, 245, 350, 1.45, (x, y) => bindArm(i, x, y)))
    );
    return {
      destroy,
      draw(reach, index, middle) {
        if (reach <= 0 || !canvas.width || !canvas.height) return;
        const w = canvas.width,
          h = canvas.height;
        const s = Math.min(
          w / (350 * (1 + 2 * view.padSide)),
          h / (350 * (1 + view.padTop))
        );
        gl.useProgram(program);
        gl.uniform4f(
          locations.project,
          (2 * s) / w,
          (-2 * s) / h,
          (-350 * s) / w,
          (2 * 350 * s) / h - 1
        );
        gl.activeTexture(gl.TEXTURE0);
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.uniform1i(locations.art, 0);
        gl.uniform1f(locations.reach, reach);
        gl.uniform2f(locations.tap, index, middle);
        gl.uniform1i(locations.panel, 0);
        sheet();
        const t = Math.max(0, Math.min(1, (reach - 0.44) / 0.32));
        gl.uniform1f(locations.boardOffset, 32 * (1 - t * t * (3 - 2 * t)));
        gl.uniform1i(locations.panel, 3);
        sheet();
        gl.uniform1i(locations.panel, 1);
        sleeves.forEach((draw, i) => {
          gl.uniform4fv(locations.joints, correction(i, reach));
          draw();
        });
        gl.uniform1i(locations.panel, 4);
        sheet();
        gl.uniform1i(locations.panel, 5);
        sleeves.forEach((draw, i) => {
          gl.uniform4fv(locations.joints, correction(i, reach));
          draw();
        });
        gl.bindVertexArray(null);
      },
    };
  } catch (err) {
    destroy();
    throw err;
  }
}
