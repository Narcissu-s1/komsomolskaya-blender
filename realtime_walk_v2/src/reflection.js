import * as THREE from 'three';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';

const BLUR_VERT = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}
`;

const BLUR_FRAG = /* glsl */ `
uniform sampler2D tSource;
uniform vec2 uStep;
varying vec2 vUv;
void main() {
  vec4 acc = texture2D(tSource, vUv) * 0.227027;
  acc += texture2D(tSource, clamp(vUv + uStep * 1.384615, vec2(0.002), vec2(0.998))) * 0.316216;
  acc += texture2D(tSource, clamp(vUv - uStep * 1.384615, vec2(0.002), vec2(0.998))) * 0.316216;
  acc += texture2D(tSource, clamp(vUv + uStep * 3.230769, vec2(0.002), vec2(0.998))) * 0.070270;
  acc += texture2D(tSource, clamp(vUv - uStep * 3.230769, vec2(0.002), vec2(0.998))) * 0.070270;
  gl_FragColor = acc;
}
`;

/**
 * 多楼层半分辨率平面镜面反射（含 2-Pass 可分离高斯模糊，模拟花岗岩抛光拉丝倒影）。
 * 依据玩家所处楼层高度自动在 y=0.0（站台层）、y=-6.38（换乘下厅/通廊）、y=31.52（上厅）间切换。
 */
export class PlanarFloorReflector {
  constructor(renderer, scene) {
    this.renderer = renderer;
    this.scene = scene;
    this.enabled = true;
    this.planeY = 0.0;
    this.floorMeshes = [];

    this.scale = 0.5;
    const w = Math.max(256, Math.round(window.innerWidth * this.scale));
    const h = Math.max(144, Math.round(window.innerHeight * this.scale));

    const rtOpts = {
      type: THREE.HalfFloatType,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      depthBuffer: true,
    };
    this.rtRaw = new THREE.WebGLRenderTarget(w, h, rtOpts);
    this.rtBlurH = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false });
    this.rtFinal = new THREE.WebGLRenderTarget(w, h, {
      type: THREE.HalfFloatType,
      depthBuffer: false,
      generateMipmaps: true,
      minFilter: THREE.LinearMipmapLinearFilter,
    });

    this.blurMat = new THREE.ShaderMaterial({
      uniforms: {
        tSource: { value: null },
        uStep: { value: new THREE.Vector2(1 / w, 0) },
      },
      vertexShader: BLUR_VERT,
      fragmentShader: BLUR_FRAG,
      depthTest: false,
      depthWrite: false,
    });
    this.quad = new FullScreenQuad(this.blurMat);

    this.mirrorCam = new THREE.PerspectiveCamera();
    this.textureMatrix = new THREE.Matrix4();
    this.uniforms = {
      tReflect: { value: this.rtFinal.texture },
      uReflectTexMatrix: { value: this.textureMatrix },
      uReflectPlaneY: { value: 0.0 },
      uReflectStrength: { value: 0.85 },
    };

    this._normal = new THREE.Vector3(0, 1, 0);
    this._planePos = new THREE.Vector3(0, 0, 0);
    this._camPos = new THREE.Vector3();
    this._view = new THREE.Vector3();
    this._lookAt = new THREE.Vector3();
    this._target = new THREE.Vector3();
    this._rotMat = new THREE.Matrix4();
    this._reflectPlane = new THREE.Plane();
    this._clipPlane = new THREE.Vector4();
    this._q = new THREE.Vector4();
  }

  registerFloorMesh(mesh) {
    if (mesh && !this.floorMeshes.includes(mesh)) {
      this.floorMeshes.push(mesh);
    }
  }

  setSize(width, height) {
    const w = Math.max(256, Math.round(width * this.scale));
    const h = Math.max(144, Math.round(height * this.scale));
    this.rtRaw.setSize(w, h);
    this.rtBlurH.setSize(w, h);
    this.rtFinal.setSize(w, h);
  }

  updatePlaneForHeight(eyeY) {
    if (eyeY > 25.0) {
      this.planeY = 31.52;
    } else if (eyeY < -2.2) {
      this.planeY = -6.38;
    } else {
      this.planeY = 0.0;
    }
    this.uniforms.uReflectPlaneY.value = this.planeY;
  }

  render(mainCamera) {
    this.updatePlaneForHeight(mainCamera.position.y);
    // 仰视看不到地面或在镜面下方时，跳过第二遍场景绘制并屏蔽旧倒影。
    const forwardY = -mainCamera.matrixWorld.elements[9];
    if (!this.enabled || this.uniforms.uReflectStrength.value <= 0 ||
        mainCamera.position.y <= this.planeY + 0.05 ||
        forwardY > Math.sin(THREE.MathUtils.degToRad(mainCamera.fov / 2)) + 0.01) {
      this.uniforms.uReflectPlaneY.value = -1000;
      return;
    }

    this._planePos.set(0, this.planeY, 0);
    this._camPos.setFromMatrixPosition(mainCamera.matrixWorld);
    this._view.subVectors(this._planePos, this._camPos).reflect(this._normal).negate().add(this._planePos);

    this._rotMat.extractRotation(mainCamera.matrixWorld);
    this._lookAt.set(0, 0, -1).applyMatrix4(this._rotMat).add(this._camPos);
    this._target.subVectors(this._planePos, this._lookAt).reflect(this._normal).negate().add(this._planePos);

    const mc = this.mirrorCam;
    mc.position.copy(this._view);
    mc.up.set(0, 1, 0).applyMatrix4(this._rotMat).reflect(this._normal);
    mc.lookAt(this._target);
    mc.far = mainCamera.far;
    mc.near = mainCamera.near;
    mc.fov = mainCamera.fov;
    mc.aspect = mainCamera.aspect;
    mc.updateMatrixWorld();
    mc.projectionMatrix.copy(mainCamera.projectionMatrix);
    mc.projectionMatrix.elements[8] *= -1;
    mc.projectionMatrix.elements[12] *= -1;

    this.textureMatrix.set(
      0.5, 0.0, 0.0, 0.5,
      0.0, 0.5, 0.0, 0.5,
      0.0, 0.0, 0.5, 0.5,
      0.0, 0.0, 0.0, 1.0
    );
    this.textureMatrix.multiply(mc.projectionMatrix);
    this.textureMatrix.multiply(mc.matrixWorldInverse);

    // 斜裁面仅裁剪镜面下方的地下结构，防止倒影穿帮
    this._reflectPlane.setFromNormalAndCoplanarPoint(this._normal, this._planePos);
    this._reflectPlane.applyMatrix4(mc.matrixWorldInverse);
    this._clipPlane.set(
      this._reflectPlane.normal.x,
      this._reflectPlane.normal.y,
      this._reflectPlane.normal.z,
      this._reflectPlane.constant
    );
    const pm = mc.projectionMatrix;
    const q = this._q;
    q.x = (Math.sign(this._clipPlane.x) + pm.elements[8]) / pm.elements[0];
    q.y = (Math.sign(this._clipPlane.y) + pm.elements[9]) / pm.elements[5];
    q.z = -1.0;
    q.w = (1.0 + pm.elements[10]) / pm.elements[14];
    this._clipPlane.multiplyScalar(2.0 / this._clipPlane.dot(q));
    pm.elements[2] = this._clipPlane.x;
    pm.elements[6] = this._clipPlane.y;
    pm.elements[10] = this._clipPlane.z + 1.0;
    pm.elements[14] = this._clipPlane.w;

    const prevStates = this.floorMeshes.map((m) => m.visible);
    for (let i = 0; i < this.floorMeshes.length; i += 1) {
      this.floorMeshes[i].visible = false;
    }

    const prevTarget = this.renderer.getRenderTarget();
    const prevXr = this.renderer.xr.enabled;
    this.renderer.xr.enabled = false;

    this.renderer.setRenderTarget(this.rtRaw);
    this.renderer.state.buffers.depth.setMask(true);
    this.renderer.clear();
    this.renderer.render(this.scene, mc);

    // 两遍可分离模糊产生柔和抛光散射倒影
    const w = this.rtRaw.width;
    const h = this.rtRaw.height;
    this.blurMat.uniforms.tSource.value = this.rtRaw.texture;
    this.blurMat.uniforms.uStep.value.set(1.6 / w, 0.0);
    this.renderer.setRenderTarget(this.rtBlurH);
    this.quad.render(this.renderer);

    this.blurMat.uniforms.tSource.value = this.rtBlurH.texture;
    this.blurMat.uniforms.uStep.value.set(0.0, 2.2 / h);
    this.renderer.setRenderTarget(this.rtFinal);
    this.quad.render(this.renderer);

    this.renderer.xr.enabled = prevXr;
    this.renderer.setRenderTarget(prevTarget);
    for (let i = 0; i < this.floorMeshes.length; i += 1) {
      this.floorMeshes[i].visible = prevStates[i];
    }
  }
}
