import { type ProcessedFanFrame } from '../dsp/types.js';
import { type SonarOrientationMode } from './imu_guidance.js';

export const FAN_HALF_ANGLE_DEG = 60.0; // 120 deg total Stake head sector (ADR-0034)
export const FAN_HALF_ANGLE_RAD = (FAN_HALF_ANGLE_DEG * Math.PI) / 180.0;

export interface FanViewport {
  readonly width: number;
  readonly height: number;
  readonly apexX: number;
  readonly apexY: number;
  readonly radiusPx: number;
  readonly invertY: boolean;
}

export interface IFanRenderer {
  uploadFrame(frame: ProcessedFanFrame): void;
  render(mode: SonarOrientationMode, rangeMaxM: number, showGrid?: boolean): void;
  resize(width: number, height: number): void;
  dispose(): void;
}

export function computeFanViewport(
  width: number,
  height: number,
  mode: SonarOrientationMode,
): FanViewport {
  const shortScreen = height < 500;
  const padX = Math.max(24, width * 0.04);
  const padTop = shortScreen ? 24 : Math.max(44, height * 0.075);
  const padBottom = shortScreen ? 62 : Math.max(82, height * 0.13);
  const availW = Math.max(64, width - padX * 2);
  const availH = Math.max(64, height - padTop - padBottom);
  // 120 deg sector chord width = 2 * R * sin(60) = sqrt(3) * R
  const maxRByWidth = availW / (2 * Math.sin(FAN_HALF_ANGLE_RAD));
  const radiusPx = Math.max(32, Math.min(availH, maxRByWidth));
  const invertY = mode === 'down';
  const apexX = width * 0.5;
  const portrait = height > width * 1.15;
  const apexY = invertY
    ? padTop
    : portrait
      ? Math.round((height + radiusPx) * 0.50)
      : height - padBottom;
  return { width, height, apexX, apexY, radiusPx, invertY };
}

export function polarToCanvas(
  vp: FanViewport,
  rangeNorm: number,
  angleDeg: number,
): { x: number; y: number } {
  const rad = (angleDeg * Math.PI) / 180.0;
  const r = rangeNorm * vp.radiusPx;
  const x = vp.apexX + r * Math.sin(rad);
  const y = vp.invertY ? vp.apexY + r * Math.cos(rad) : vp.apexY - r * Math.cos(rad);
  return { x, y };
}

export const FAN_VERTEX_SHADER = `#version 300 es
precision highp float;
const vec2 POS[4] = vec2[4](
  vec2(-1.0, -1.0),
  vec2( 1.0, -1.0),
  vec2(-1.0,  1.0),
  vec2( 1.0,  1.0)
);
out vec2 vUv;
void main() {
  vec2 p = POS[gl_VertexID];
  vUv = p * 0.5 + 0.5;
  gl_Position = vec4(p, 0.0, 1.0);
}
`;

export const FAN_FRAGMENT_SHADER = `#version 300 es
precision highp float;
in vec2 vUv;
uniform sampler2D uFanTex;
uniform vec2 uResolution;
uniform vec2 uApex;
uniform float uRadius;
uniform float uHalfAngleRad;
uniform float uInvertY;
uniform float uRangeRings;
uniform float uGridEnabled;
out vec4 fragColor;

void main() {
  vec2 px = vec2(vUv.x * uResolution.x, (1.0 - vUv.y) * uResolution.y);
  float dx = px.x - uApex.x;
  float dy = uInvertY > 0.5 ? (px.y - uApex.y) : (uApex.y - px.y);
  float rPx = length(vec2(dx, dy));
  float rNorm = rPx / max(uRadius, 1.0);
  float theta = atan(dx, max(dy, 0.0001));

  if (dy < 0.0 || rNorm > 1.003 || abs(theta) > uHalfAngleRad + 0.005) {
    fragColor = vec4(0.031, 0.035, 0.039, 1.0);
    return;
  }

  float borderDist = min(abs(rNorm - 1.0) * uRadius, abs(abs(theta) - uHalfAngleRad) * rPx);
  float uRange = clamp(rNorm, 0.0, 1.0);
  float vBeam = clamp((theta + uHalfAngleRad) / (2.0 * uHalfAngleRad), 0.0, 1.0);
  vec4 sampleCol = texture(uFanTex, vec2(uRange, vBeam));

  vec3 bg = vec3(0.024, 0.027, 0.031);
  vec3 col = mix(bg, sampleCol.rgb, sampleCol.a);

  if (uGridEnabled > 0.5) {
    float pxPerRing = uRadius / max(uRangeRings, 1.0);
    float ringDistPx = abs(fract(rNorm * uRangeRings + 0.5) - 0.5) * pxPerRing;
    float majorRing = 1.0 - smoothstep(0.55, 1.25, ringDistPx);
    float subRingDistPx = abs(fract(rNorm * uRangeRings * 2.0 + 0.5) - 0.5) * (pxPerRing * 0.5);
    float dash = step(0.45, fract(theta * 28.0));
    float minorRing = (1.0 - smoothstep(0.45, 1.0, subRingDistPx)) * dash * 0.30;

    float azDeg = abs(degrees(theta));
    float azDistPx = min(mod(azDeg, 30.0), 30.0 - mod(azDeg, 30.0)) * (3.14159265 / 180.0) * rPx;
    float azLine = (1.0 - smoothstep(0.5, 1.15, azDistPx)) * 0.65;
    float grid = max(max(majorRing * 0.28, minorRing * 0.16), azLine * 0.26);
    col = mix(col, vec3(0.72, 0.75, 0.78), grid);
  }

  if (borderDist < 1.2) {
    col = mix(col, vec3(0.46, 0.49, 0.53), 0.75);
  }
  fragColor = vec4(col, 1.0);
}
`;

// High-contrast WebGL2 120-degree live sonar fan renderer (UI-1 >=30 fps, UI-3 sunlight usable).
export class WebGL2FanRenderer implements IFanRenderer {
  private readonly gl: WebGL2RenderingContext;
  private readonly program: WebGLProgram;
  private readonly texture: WebGLTexture;
  private readonly vao: WebGLVertexArrayObject;
  private readonly uniforms: Record<string, WebGLUniformLocation | null>;
  private width = 1;
  private height = 1;
  private texW = 0;
  private texH = 0;

  constructor(canvas: HTMLCanvasElement) {
    const gl = canvas.getContext('webgl2', {
      alpha: false,
      antialias: true,
      powerPreference: 'high-performance',
    });
    if (!gl) {
      throw new Error('WebGL2 context unavailable');
    }
    this.gl = gl;
    this.program = this.linkProgram(FAN_VERTEX_SHADER, FAN_FRAGMENT_SHADER);

    const vao = gl.createVertexArray();
    const tex = gl.createTexture();
    if (!vao || !tex) {
      throw new Error('Failed to allocate WebGL2 VAO or fan texture');
    }
    this.vao = vao;
    this.texture = tex;

    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    // Seed 1x1 dark pixel until first FLS1 ping arrives
    gl.texImage2D(
      gl.TEXTURE_2D,
      0,
      gl.RGBA,
      1,
      1,
      0,
      gl.RGBA,
      gl.UNSIGNED_BYTE,
      new Uint8Array([8, 12, 20, 255]),
    );

    this.uniforms = {
      uFanTex: gl.getUniformLocation(this.program, 'uFanTex'),
      uResolution: gl.getUniformLocation(this.program, 'uResolution'),
      uApex: gl.getUniformLocation(this.program, 'uApex'),
      uRadius: gl.getUniformLocation(this.program, 'uRadius'),
      uHalfAngleRad: gl.getUniformLocation(this.program, 'uHalfAngleRad'),
      uInvertY: gl.getUniformLocation(this.program, 'uInvertY'),
      uRangeRings: gl.getUniformLocation(this.program, 'uRangeRings'),
      uGridEnabled: gl.getUniformLocation(this.program, 'uGridEnabled'),
    };
    this.resize(canvas.width || 640, canvas.height || 400);
  }

  uploadFrame(frame: ProcessedFanFrame): void {
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    if (frame.rangeBins !== this.texW || frame.beamCount !== this.texH) {
      gl.texImage2D(
        gl.TEXTURE_2D,
        0,
        gl.RGBA,
        frame.rangeBins,
        frame.beamCount,
        0,
        gl.RGBA,
        gl.UNSIGNED_BYTE,
        frame.rgba,
      );
      this.texW = frame.rangeBins;
      this.texH = frame.beamCount;
    } else {
      gl.texSubImage2D(
        gl.TEXTURE_2D,
        0,
        0,
        0,
        frame.rangeBins,
        frame.beamCount,
        gl.RGBA,
        gl.UNSIGNED_BYTE,
        frame.rgba,
      );
    }
  }

  resize(width: number, height: number): void {
    this.width = Math.max(1, Math.floor(width));
    this.height = Math.max(1, Math.floor(height));
    this.gl.viewport(0, 0, this.width, this.height);
  }

  render(mode: SonarOrientationMode, rangeMaxM: number, showGrid = true): void {
    const gl = this.gl;
    const vp = computeFanViewport(this.width, this.height, mode);
    const rings = rangeMaxM <= 15 ? 3 : rangeMaxM <= 30 ? 4 : 6;

    gl.useProgram(this.program);
    gl.bindVertexArray(this.vao);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    gl.uniform1i(this.uniforms.uFanTex, 0);
    gl.uniform2f(this.uniforms.uResolution, vp.width, vp.height);
    gl.uniform2f(this.uniforms.uApex, vp.apexX, vp.apexY);
    gl.uniform1f(this.uniforms.uRadius, vp.radiusPx);
    gl.uniform1f(this.uniforms.uHalfAngleRad, FAN_HALF_ANGLE_RAD);
    gl.uniform1f(this.uniforms.uInvertY, vp.invertY ? 1.0 : 0.0);
    gl.uniform1f(this.uniforms.uRangeRings, rings);
    gl.uniform1f(this.uniforms.uGridEnabled, showGrid ? 1.0 : 0.0);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  dispose(): void {
    this.gl.deleteTexture(this.texture);
    this.gl.deleteVertexArray(this.vao);
    this.gl.deleteProgram(this.program);
  }

  private linkProgram(vsSrc: string, fsSrc: string): WebGLProgram {
    const gl = this.gl;
    const vs = this.compileShader(gl.VERTEX_SHADER, vsSrc);
    const fs = this.compileShader(gl.FRAGMENT_SHADER, fsSrc);
    const prog = gl.createProgram();
    if (!prog) throw new Error('Failed to create WebGL2 program');
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    gl.deleteShader(vs);
    gl.deleteShader(fs);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      const log = gl.getProgramInfoLog(prog) ?? 'unknown link error';
      gl.deleteProgram(prog);
      throw new Error(`WebGL2 program link failed: ${log}`);
    }
    return prog;
  }

  private compileShader(type: number, source: string): WebGLShader {
    const gl = this.gl;
    const sh = gl.createShader(type);
    if (!sh) throw new Error('Failed to create WebGL2 shader');
    gl.shaderSource(sh, source);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      const log = gl.getShaderInfoLog(sh) ?? 'unknown compile error';
      gl.deleteShader(sh);
      throw new Error(`WebGL2 shader compile failed: ${log}`);
    }
    return sh;
  }
}
