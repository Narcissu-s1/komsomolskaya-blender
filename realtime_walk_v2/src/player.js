import * as THREE from 'three';

/**
 * 第一人称漫游控制器：胶囊体 BVH 步行碰撞 + 自由飞行 + 60 秒自动导览。
 */
export class WalkPlayer {
  constructor(camera, domElement, bvh, tourData) {
    this.camera = camera;
    this.dom = domElement;
    this.bvh = bvh;
    this.tour = tourData;

    this.radius = 0.33;
    this.height = 1.74;
    this.eyeHeight = 1.60;
    this.walkSpeed = 1.95;
    this.sprintSpeed = 4.10;
    this.flySpeed = 5.5;
    this.flyFastSpeed = 13.0;

    // 胶囊体脚底世界坐标（Three.js Y-up）
    this.feetPos = new THREE.Vector3(-0.22, 0.0, 54.61);
    this.velocity = new THREE.Vector3();
    this.onGround = true;

    this.yaw = 0;
    this.pitch = 0;
    this.flyMode = false;
    this.tourActive = false;
    this.tourTime = 0;
    this.walkPhase = 0;
    this.defaultFov = 58;

    this.keys = new Set();
    this.joyMove = new THREE.Vector2(0, 0);
    this.dragging = false;
    this.lastPointer = new THREE.Vector2();
    this.touchLookId = null;

    // 复用临时向量以减少 GC
    this._seg = new THREE.Line3();
    this._box = new THREE.Box3();
    this._triPt = new THREE.Vector3();
    this._capPt = new THREE.Vector3();
    this._triNormal = new THREE.Vector3();
    this._push = new THREE.Vector3();
    this._fwd = new THREE.Vector3();
    this._right = new THREE.Vector3();
    this._move = new THREE.Vector3();
    this._qA = new THREE.Quaternion();
    this._qB = new THREE.Quaternion();
    this._vA = new THREE.Vector3();
    this._vB = new THREE.Vector3();

    this.onModeChange = null;
  }

  bindEvents() {
    window.addEventListener('keydown', (e) => {
      if (e.repeat) return;
      if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
      if (document.querySelector('dialog[open]')) return;
      const code = e.code;
      this.keys.add(code);
      if (['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(code)) {
        if (this.tourActive) this.stopTour();
      }
      if (code === 'Space' && !this.tourActive) {
        e.preventDefault();
        this.jump();
      }
      if (code === 'KeyF') this.setFlyMode(!this.flyMode);
      if (code === 'KeyT') this.toggleTour();
    });

    window.addEventListener('keyup', (e) => {
      this.keys.delete(e.code);
    });

    window.addEventListener('blur', () => this.keys.clear());

    this.dom.addEventListener('pointerdown', (e) => {
      if (e.pointerType === 'touch') {
        if (this.touchLookId === null) {
          this.touchLookId = e.pointerId;
          this.lastPointer.set(e.clientX, e.clientY);
        }
        return;
      }
      if (e.button !== 0) return;
      this.dragging = true;
      this.lastPointer.set(e.clientX, e.clientY);
      if (document.pointerLockElement !== this.dom && this.dom.requestPointerLock) {
        try {
          const res = this.dom.requestPointerLock();
          if (res && typeof res.catch === 'function') res.catch(() => {});
        } catch {
          // 某些无头或嵌入环境不支持 PointerLock 时，自动降级为拖拽视角
        }
      }
    });

    window.addEventListener('pointermove', (e) => {
      if (document.pointerLockElement === this.dom) {
        this._rotateBy(e.movementX, e.movementY, 0.0021);
        return;
      }
      if (e.pointerType === 'touch' && e.pointerId === this.touchLookId) {
        const dx = e.clientX - this.lastPointer.x;
        const dy = e.clientY - this.lastPointer.y;
        this.lastPointer.set(e.clientX, e.clientY);
        this._rotateBy(dx, dy, 0.0036);
        return;
      }
      if (this.dragging && e.buttons & 1) {
        const dx = e.clientX - this.lastPointer.x;
        const dy = e.clientY - this.lastPointer.y;
        this.lastPointer.set(e.clientX, e.clientY);
        this._rotateBy(dx, dy, 0.0032);
      }
    });

    window.addEventListener('pointerup', (e) => {
      if (e.pointerId === this.touchLookId) this.touchLookId = null;
      this.dragging = false;
    });
  }

  _rotateBy(dx, dy, sens) {
    if (this.tourActive && (Math.abs(dx) > 2 || Math.abs(dy) > 2)) {
      this.stopTour();
    }
    this.yaw -= dx * sens;
    this.pitch = THREE.MathUtils.clamp(this.pitch - dy * sens, -1.48, 1.48);
  }

  teleport(eyePos, yawDeg = 0, pitchDeg = 0) {
    this.stopTour();
    this.velocity.set(0, 0, 0);
    this.feetPos.set(eyePos[0], eyePos[1] - this.eyeHeight, eyePos[2]);
    // panoramas.py 约定: yaw=0 看向 Blender +Y（即 Three.js -Z），右转为正
    this.yaw = -THREE.MathUtils.degToRad(yawDeg);
    this.pitch = THREE.MathUtils.degToRad(pitchDeg);
    this.onGround = false;
    this._syncCamera(0);
  }

  jump() {
    if (this.tourActive || this.flyMode || !this.onGround) return;
    this.onGround = false;
    // 跳高约 1.2 米，足以从轨床回到站台。
    this.velocity.y = 6.7;
  }

  setFlyMode(enabled) {
    this.flyMode = Boolean(enabled);
    this.onGround = false;
    if (this.flyMode) this.stopTour();
    this.velocity.set(0, 0, 0);
    if (this.onModeChange) this.onModeChange(this.getModeLabel());
  }

  toggleTour() {
    if (this.tourActive) {
      this.stopTour();
    } else {
      this.flyMode = false;
      this.tourActive = true;
      this.tourTime = 0;
      if (this.onModeChange) this.onModeChange(this.getModeLabel());
    }
  }

  stopTour() {
    if (!this.tourActive) return;
    this.tourActive = false;
    this.onGround = false;
    if (Math.abs(this.camera.fov - this.defaultFov) > 0.1) {
      this.camera.fov = this.defaultFov;
      this.camera.updateProjectionMatrix();
    }
    // 从当前相机姿态同步 yaw / pitch，接管时视角无缝衔接
    const euler = new THREE.Euler().setFromQuaternion(this.camera.quaternion, 'YXZ');
    this.yaw = euler.y;
    this.pitch = THREE.MathUtils.clamp(euler.x, -1.48, 1.48);
    this.feetPos.set(
      this.camera.position.x,
      this.camera.position.y - this.eyeHeight,
      this.camera.position.z
    );
    this.velocity.set(0, 0, 0);
    if (this.onModeChange) this.onModeChange(this.getModeLabel());
  }

  getModeLabel() {
    if (this.tourActive) return '自动导览';
    return this.flyMode ? '自由飞行' : '步行';
  }

  _updateTour(dt) {
    const frames = this.tour.keyframes;
    const dur = this.tour.duration;
    this.tourTime = (this.tourTime + dt) % dur;

    let i = 0;
    while (i < frames.length - 2 && frames[i + 1].t < this.tourTime) {
      i += 1;
    }
    const a = frames[i];
    const b = frames[i + 1];
    const span = Math.max(1e-4, b.t - a.t);
    const alpha = THREE.MathUtils.clamp((this.tourTime - a.t) / span, 0, 1);

    this._vA.set(a.pos[0], a.pos[1], a.pos[2]);
    this._vB.set(b.pos[0], b.pos[1], b.pos[2]);
    this.camera.position.lerpVectors(this._vA, this._vB, alpha);

    this._qA.set(a.quat[0], a.quat[1], a.quat[2], a.quat[3]);
    this._qB.set(b.quat[0], b.quat[1], b.quat[2], b.quat[3]);
    this.camera.quaternion.slerpQuaternions(this._qA, this._qB, alpha);

    if (Math.abs(this.camera.fov - this.tour.fovDeg) > 0.1) {
      this.camera.fov = this.tour.fovDeg;
      this.camera.updateProjectionMatrix();
    }
    this.feetPos.set(
      this.camera.position.x,
      this.camera.position.y - this.eyeHeight,
      this.camera.position.z
    );
  }

  _readInputAxes() {
    let f = 0;
    let r = 0;
    let u = 0;
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) f += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) f -= 1;
    if (this.keys.has('KeyD') || this.keys.has('ArrowRight')) r += 1;
    if (this.keys.has('KeyA') || this.keys.has('ArrowLeft')) r -= 1;
    if (this.keys.has('Space')) u += 1;
    if (this.keys.has('KeyC') || this.keys.has('ControlLeft') || this.keys.has('ControlRight')) u -= 1;

    f += this.joyMove.y;
    r += this.joyMove.x;
    const sprint = this.keys.has('ShiftLeft') || this.keys.has('ShiftRight');
    return { f, r, u, sprint };
  }

  _resolveCapsuleCollisions() {
    if (!this.bvh) return;
    const r = this.radius;
    const segBottomY = this.feetPos.y + r;
    const segTopY = this.feetPos.y + this.height - r;

    this._seg.start.set(this.feetPos.x, segBottomY, this.feetPos.z);
    this._seg.end.set(this.feetPos.x, segTopY, this.feetPos.z);

    this._box.min.set(this.feetPos.x - r - 0.05, this.feetPos.y - 0.05, this.feetPos.z - r - 0.05);
    this._box.max.set(this.feetPos.x + r + 0.05, this.feetPos.y + this.height + 0.05, this.feetPos.z + r + 0.05);

    let grounded = false;
    const triPt = this._triPt;
    const capPt = this._capPt;
    const triNormal = this._triNormal;
    const push = this._push;
    const seg = this._seg;
    const box = this._box;

    this.bvh.shapecast({
      intersectsBounds: (nodeBox) => nodeBox.intersectsBox(box),
      intersectsTriangle: (tri) => {
        const dist = tri.closestPointToSegment(seg, triPt, capPt);
        if (dist < r) {
          const depth = r - dist;
          if (dist > 1e-6) {
            push.subVectors(capPt, triPt).divideScalar(dist);
          } else {
            tri.getNormal(triNormal);
            push.copy(triNormal);
          }
          // 只沿竖直方向消除脚下穿透，避免吸地力在斜坡上将玩家推回下方。
          // 用实际接触方向区分脚下、侧壁和头顶，不能靠网格的绕序判定落地。
          // 允许跨过高约 18 厘米的轨顶，保留竖直墙、柱与栏杆的侧向阻挡。
          if (push.y > 0.35) {
            grounded = this.velocity.y <= 0;
            push.set(0, 1 / push.y, 0);
          } else if (push.y < -0.48 && this.velocity.y > 0) {
            this.velocity.y = 0;
          }
          seg.start.addScaledVector(push, depth);
          seg.end.addScaledVector(push, depth);
          box.min.addScaledVector(push, depth);
          box.max.addScaledVector(push, depth);
        }
      },
    });

    this.feetPos.set(seg.start.x, seg.start.y - r, seg.start.z);
    this.onGround = grounded;
  }

  _syncCamera(bobOffset) {
    this.camera.position.set(
      this.feetPos.x,
      this.feetPos.y + this.eyeHeight + bobOffset,
      this.feetPos.z
    );
    const euler = new THREE.Euler(this.pitch, this.yaw, 0, 'YXZ');
    this.camera.quaternion.setFromEuler(euler);
  }

  update(dtRaw) {
    const dt = Math.min(dtRaw, 0.05);
    if (this.tourActive) {
      this._updateTour(dt);
      return;
    }

    const { f, r, u, sprint } = this._readInputAxes();

    if (this.flyMode) {
      const speed = sprint ? this.flyFastSpeed : this.flySpeed;
      const euler = new THREE.Euler(this.pitch, this.yaw, 0, 'YXZ');
      this._fwd.set(0, 0, -1).applyEuler(euler);
      this._right.set(1, 0, 0).applyEuler(euler);
      this._move.set(0, 0, 0);
      this._move.addScaledVector(this._fwd, f);
      this._move.addScaledVector(this._right, r);
      this._move.y += u;
      if (this._move.lengthSq() > 1e-6) {
        this._move.normalize().multiplyScalar(speed * dt);
        this.feetPos.add(this._move);
      }
      this._syncCamera(0);
      return;
    }

    // 步行模式：沿水平朝向移动 + 5 子步胶囊碰撞
    const speed = sprint ? this.sprintSpeed : this.walkSpeed;
    this._fwd.set(-Math.sin(this.yaw), 0, -Math.cos(this.yaw));
    this._right.set(Math.cos(this.yaw), 0, -Math.sin(this.yaw));
    this._move.set(0, 0, 0);
    this._move.addScaledVector(this._fwd, f);
    this._move.addScaledVector(this._right, r);
    const hasMove = this._move.lengthSq() > 1e-6;
    if (hasMove) {
      this._move.normalize().multiplyScalar(speed);
    }

    const substeps = 5;
    const subDt = dt / substeps;
    for (let s = 0; s < substeps; s += 1) {
      // 静止落地后保持接触点，避免在斜坡反复施加重力而缓慢下滑。
      if (!hasMove && this.onGround) break;
      this.feetPos.x += this._move.x * subDt;
      this.feetPos.z += this._move.z * subDt;

      // 静止站立斜坡时不加横向滑落，仅移动或腾空时给温和吸地重力
      if (!this.onGround) {
        this.velocity.y = Math.max(-18.0, this.velocity.y - 18.0 * subDt);
        this.feetPos.y += this.velocity.y * subDt;
      } else {
        this.feetPos.y -= 2.8 * subDt;
        this.velocity.y = 0;
      }

      this._resolveCapsuleCollisions();
      if (this.onGround && this.velocity.y < 0) {
        this.velocity.y = 0;
      }
    }

    // 从模型外切回步行时，若脚下没有任何楼层，恢复飞行以免持续下坠。
    const bounds = this.bvh?.geometry.boundingBox;
    if (bounds && this.feetPos.y < bounds.min.y - this.height) {
      this.setFlyMode(true);
    }

    let bob = 0;
    if (this.onGround && hasMove) {
      this.walkPhase += dt * (sprint ? 10.5 : 7.5);
      bob = Math.sin(this.walkPhase) * 0.016;
    }
    this._syncCamera(bob);
  }
}
