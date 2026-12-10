import { type ProcessedFanFrame } from '../dsp/types.js';
import { type TargetDepthTelemetry } from '../protocol/types.js';
import { FAN_FRAGMENT_SHADER, FAN_VERTEX_SHADER } from './fan_shaders.js';
import { type SonarOrientationMode } from './imu_guidance.js';
import { NORDIC_THEMES, type UiThemeMode } from './theme.js';

export { FAN_FRAGMENT_SHADER, FAN_VERTEX_SHADER };

export const FAN_HALF_ANGLE_DEG = 60.0; // 120 deg total Stake head sector (ADR-0034)
export const FAN_HALF_ANGLE_RAD = (FAN_HALF_ANGLE_DEG * Math.PI) / 180.0;
export const MAX_SHADER_FISH = 16;

export interface FanViewport {
  readonly width: number;
  readonly height: number;
  readonly apexX: number;
  readonly apexY: number;
  readonly radiusPx: number;
  readonly invertY: boolean;
  readonly centerAngleDeg: number;
  readonly mode: SonarOrientationMode;
}

export interface FanRenderOptions {
  readonly showGrid?: boolean;
  readonly themeMode?: UiThemeMode;
  readonly sunContrast?: boolean;
  readonly depthShade?: boolean;
  readonly paletteId?: number;
  readonly sizeGrayCutoff?: number;
  readonly waterDepthM?: number;
  readonly targets?: readonly TargetDepthTelemetry[];
}

export interface IFanRenderer {
  uploadFrame(frame: ProcessedFanFrame): void;
  render(
    mode: SonarOrientationMode,
    rangeMaxM: number,
    showGrid?: boolean,
    opts?: FanRenderOptions,
  ): void;
  resize(width: number, height: number): void;
  dispose(): void;
}

export function computeFanViewport(
  width: number,
  height: number,
  mode: SonarOrientationMode,
): FanViewport {
  const shortScreen = height < 520;
  const padX = Math.max(32, width * 0.045);
  const padTop = shortScreen ? 24 : Math.max(40, height * 0.065);
  const padBottom = shortScreen ? 28 : Math.max(36, height * 0.055);
  const availW = Math.max(64, width - padX * 2);
  const availH = Math.max(64, height - padTop - padBottom);

  if (mode === 'forward') {
    // Forward vertical slice: +60 deg local = flat water surface rightward (+90 deg), -30 deg = straight down (0 deg)
    const fwdTop = shortScreen ? 46 : Math.max(68, height * 0.11);
    const fwdAvailH = Math.max(64, height - fwdTop - padBottom - 26);
    const radiusPx = Math.max(32, Math.min(fwdAvailH, availW / 1.5));
    const apexX = Math.round(padX + (availW - 1.5 * radiusPx) * 0.5 + 0.5 * radiusPx);
    return { width, height, apexX, apexY: fwdTop, radiusPx, invertY: true, centerAngleDeg: 30, mode };
  }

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
  return { width, height, apexX, apexY, radiusPx, invertY, centerAngleDeg: 0, mode };
}

export function polarToCanvas(
  vp: FanViewport,
  rangeNorm: number,
  angleDeg: number,
): { x: number; y: number } {
  const rad = ((angleDeg + vp.centerAngleDeg) * Math.PI) / 180.0;
  const r = rangeNorm * vp.radiusPx;
  const x = vp.apexX + r * Math.sin(rad);
  const y = vp.invertY ? vp.apexY + r * Math.cos(rad) : vp.apexY - r * Math.cos(rad);
  return { x, y };
}

// High-contrast WebGL2 120-degree live sonar fan renderer (UI-1 >=30 fps, UI-3 sunlight usable).
export class WebGL2FanRenderer implements IFanRenderer {
  private readonly gl: WebGL2RenderingContext;
  private readonly program: WebGLProgram;
  private readonly texture: WebGLTexture;
  private readonly vao: WebGLVertexArrayObject;
  private readonly uniforms: Record<string, WebGLUniformLocation | null>;
  private readonly fishBuf = new Float32Array(MAX_SHADER_FISH * 4);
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
    if (!gl) throw new Error('WebGL2 context unavailable');
    this.gl = gl;
    this.program = this.linkProgram(FAN_VERTEX_SHADER, FAN_FRAGMENT_SHADER);

    const vao = gl.createVertexArray();
    const tex = gl.createTexture();
    if (!vao || !tex) throw new Error('Failed to allocate WebGL2 VAO or fan texture');
    this.vao = vao;
    this.texture = tex;

    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([4, 8, 14, 255]));

    this.uniforms = {
      uFanTex: gl.getUniformLocation(this.program, 'uFanTex'),
      uResolution: gl.getUniformLocation(this.program, 'uResolution'),
      uApex: gl.getUniformLocation(this.program, 'uApex'),
      uRadius: gl.getUniformLocation(this.program, 'uRadius'),
      uHalfAngleRad: gl.getUniformLocation(this.program, 'uHalfAngleRad'),
      uCenterAngleRad: gl.getUniformLocation(this.program, 'uCenterAngleRad'),
      uInvertY: gl.getUniformLocation(this.program, 'uInvertY'),
      uRangeRings: gl.getUniformLocation(this.program, 'uRangeRings'),
      uGridEnabled: gl.getUniformLocation(this.program, 'uGridEnabled'),
      uOuterBg: gl.getUniformLocation(this.program, 'uOuterBg'),
      uFanBg: gl.getUniformLocation(this.program, 'uFanBg'),
      uGridCol: gl.getUniformLocation(this.program, 'uGridCol'),
      uBorderCol: gl.getUniformLocation(this.program, 'uBorderCol'),
      uGridStrength: gl.getUniformLocation(this.program, 'uGridStrength'),
      uContrastBoost: gl.getUniformLocation(this.program, 'uContrastBoost'),
      uLightMode: gl.getUniformLocation(this.program, 'uLightMode'),
      uDepthShade: gl.getUniformLocation(this.program, 'uDepthShade'),
      uPaletteId: gl.getUniformLocation(this.program, 'uPaletteId'),
      uSizeGrayCutoff: gl.getUniformLocation(this.program, 'uSizeGrayCutoff'),
      uGrayFloor: gl.getUniformLocation(this.program, 'uGrayFloor'),
      uGrayGain: gl.getUniformLocation(this.program, 'uGrayGain'),
      uFishCount: gl.getUniformLocation(this.program, 'uFishCount'),
      uFishData: gl.getUniformLocation(this.program, 'uFishData'),
    };
    this.resize(canvas.width || 640, canvas.height || 400);
  }

  uploadFrame(frame: ProcessedFanFrame): void {
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    if (frame.rangeBins !== this.texW || frame.beamCount !== this.texH) {
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, frame.rangeBins, frame.beamCount, 0, gl.RGBA, gl.UNSIGNED_BYTE, frame.rgba);
      this.texW = frame.rangeBins;
      this.texH = frame.beamCount;
    } else {
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, frame.rangeBins, frame.beamCount, gl.RGBA, gl.UNSIGNED_BYTE, frame.rgba);
    }
  }

  resize(width: number, height: number): void {
    this.width = Math.max(1, Math.floor(width));
    this.height = Math.max(1, Math.floor(height));
    this.gl.viewport(0, 0, this.width, this.height);
  }

  render(
    mode: SonarOrientationMode,
    rangeMaxM: number,
    showGrid = true,
    opts: FanRenderOptions = {},
  ): void {
    const gl = this.gl;
    const themeMode = opts.themeMode ?? 'dark';
    const vp = computeFanViewport(this.width, this.height, mode);
    const rings = rangeMaxM <= 15 ? 3 : rangeMaxM <= 30 ? 4 : 6;
    const t = NORDIC_THEMES[themeMode];
    const contrast = t.contrastBoost + (opts.sunContrast ? 0.22 : 0.0);
    const waterD = Math.max(0.5, opts.waterDepthM ?? 1.5);
    const targets = opts.targets ?? [];
    const nFish = Math.min(MAX_SHADER_FISH, targets.length);
    for (let i = 0; i < nFish; i++) {
      const f = targets[i];
      this.fishBuf[i * 4 + 0] = Math.max(0, Math.min(1, f.rangeM / Math.max(1, rangeMaxM)));
      this.fishBuf[i * 4 + 1] = Math.max(0, Math.min(1, (f.bearingDeg + 60) / 120));
      this.fishBuf[i * 4 + 2] = Math.max(0, Math.min(1, f.depthM / waterD));
      this.fishBuf[i * 4 + 3] = Math.max(0.032, Math.min(0.075, 0.026 + (f.sizeCm / 100) * 0.042));
    }

    gl.useProgram(this.program);
    gl.bindVertexArray(this.vao);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    gl.uniform1i(this.uniforms.uFanTex, 0);
    gl.uniform2f(this.uniforms.uResolution, vp.width, vp.height);
    gl.uniform2f(this.uniforms.uApex, vp.apexX, vp.apexY);
    gl.uniform1f(this.uniforms.uRadius, vp.radiusPx);
    gl.uniform1f(this.uniforms.uHalfAngleRad, FAN_HALF_ANGLE_RAD);
    gl.uniform1f(this.uniforms.uCenterAngleRad, (vp.centerAngleDeg * Math.PI) / 180.0);
    gl.uniform1f(this.uniforms.uInvertY, vp.invertY ? 1.0 : 0.0);
    gl.uniform1f(this.uniforms.uRangeRings, rings);
    gl.uniform1f(this.uniforms.uGridEnabled, showGrid ? 1.0 : 0.0);
    gl.uniform3f(this.uniforms.uOuterBg, t.outerBg.r, t.outerBg.g, t.outerBg.b);
    gl.uniform3f(this.uniforms.uFanBg, t.fanBg.r, t.fanBg.g, t.fanBg.b);
    gl.uniform3f(this.uniforms.uGridCol, t.gridCol.r, t.gridCol.g, t.gridCol.b);
    gl.uniform3f(this.uniforms.uBorderCol, t.borderCol.r, t.borderCol.g, t.borderCol.b);
    gl.uniform1f(this.uniforms.uGridStrength, t.gridStrength);
    gl.uniform1f(this.uniforms.uContrastBoost, contrast);
    gl.uniform1f(this.uniforms.uLightMode, themeMode === 'light' ? 1.0 : 0.0);
    gl.uniform1f(this.uniforms.uDepthShade, opts.depthShade ? 1.0 : 0.0);
    gl.uniform1i(this.uniforms.uPaletteId, opts.paletteId ?? 0);
    gl.uniform1f(this.uniforms.uSizeGrayCutoff, opts.sizeGrayCutoff ?? 0.0);
    gl.uniform1f(this.uniforms.uGrayFloor, t.grayFloor);
    gl.uniform1f(this.uniforms.uGrayGain, t.grayGain);
    gl.uniform1i(this.uniforms.uFishCount, nFish);
    gl.uniform4fv(this.uniforms.uFishData, this.fishBuf);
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
