import * as THREE from 'three';

/**
 * 封装 HUD 状态更新、原生 <dialog> 传送与说明弹窗、移动端虚拟摇杆与音乐开关。
 */
export function setupUI({ player, meta, onSelectViewpoint, musicEnabled }) {
  const zoneLabel = document.getElementById('zone-label');
  const modePill = document.getElementById('mode-pill');
  const coordReadout = document.getElementById('coord-readout');
  const lockHint = document.getElementById('lock-hint');

  const btnTour = document.getElementById('btn-tour');
  const btnFly = document.getElementById('btn-fly');
  const btnAudio = document.getElementById('btn-audio');
  const btnTeleport = document.getElementById('btn-teleport');
  const btnHelp = document.getElementById('btn-help');

  const teleportDialog = document.getElementById('teleport-dialog');
  const teleportGrid = document.getElementById('teleport-grid');
  const helpDialog = document.getElementById('help-dialog');
  const touchControls = document.getElementById('touch-controls');
  const joystick = document.getElementById('joystick');
  const joystickKnob = document.getElementById('joystick-knob');
  const btnUp = document.getElementById('btn-up');
  const btnDown = document.getElementById('btn-down');
  const touch = window.matchMedia('(pointer: coarse)').matches;

  // Invoker commands (command/commandfor) 兼容回退
  if (!('commandForElement' in HTMLButtonElement.prototype)) {
    btnTeleport.addEventListener('click', () => teleportDialog.showModal());
    btnHelp.addEventListener('click', () => helpDialog.showModal());
    document.getElementById('teleport-close').addEventListener('click', () => teleportDialog.close());
  }

  // Safari 等尚未支持 dialog[closedby="any"] 时的外点关闭回退（遵循 Modern Web Guidance）
  if (!('closedBy' in HTMLDialogElement.prototype)) {
    const outside = (e, dlg) => {
      const r = dlg.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    for (const dlg of document.querySelectorAll('dialog[closedby="any"]')) {
      let pressedOutside = false;
      dlg.addEventListener('pointerdown', (e) => {
        pressedOutside = outside(e, dlg);
      });
      dlg.addEventListener('pointerup', (e) => {
        if (pressedOutside && outside(e, dlg)) dlg.close();
      });
    }
  }

  for (const vp of meta.viewpoints) {
    const card = document.createElement('button');
    card.type = 'button';
    card.className = 'tp-card';
    card.innerHTML = `<small>${vp.zone}</small><strong>${vp.title}</strong><span>${vp.caption}</span>`;
    card.addEventListener('click', () => {
      onSelectViewpoint(vp);
      teleportDialog.close();
    });
    teleportGrid.appendChild(card);
  }

  function syncModeButtons() {
    modePill.textContent = player.getModeLabel();
    btnTour.setAttribute('aria-pressed', String(player.tourActive));
    btnFly.setAttribute('aria-pressed', String(player.flyMode));
    btnUp.hidden = player.tourActive;
    btnUp.textContent = player.flyMode ? '上升' : '跳跃';
    btnDown.hidden = !player.flyMode;
    updateHint();
  }
  player.onModeChange = syncModeButtons;

  btnTour.addEventListener('click', () => {
    player.toggleTour();
    syncModeButtons();
  });

  btnFly.addEventListener('click', () => {
    player.setFlyMode(!player.flyMode);
    syncModeButtons();
  });

  // 指针锁定状态提示
  function updateHint() {
    if (touch) {
      lockHint.textContent = '左侧摇杆移动 · 拖动画面转向 · 右侧控制高度';
      return;
    }
    const locked = document.pointerLockElement === player.dom;
    const pointer = locked ? 'Esc 释放鼠标' : '点击画面锁定视角';
    const action = player.flyMode ? '空格上升 · C 下降 · F 步行' : '空格跳跃 · F 自由飞行';
    lockHint.textContent = `${pointer} · WASD 移动 · Shift 加速 · ${action}`;
  }
  document.addEventListener('pointerlockchange', updateHint);
  syncModeButtons();

  const music = new Audio(new URL('./metro-music.mp3', import.meta.url).href);
  music.loop = true;
  music.volume = 0.52;
  function syncMusic() {
    btnAudio.setAttribute('aria-pressed', String(!music.paused));
  }
  music.addEventListener('play', syncMusic);
  music.addEventListener('pause', syncMusic);
  function startMusic() {
    music.play().catch(syncMusic);
  }
  function toggleAudio() {
    player.dom.removeEventListener('pointerdown', startMusic);
    if (music.paused) startMusic();
    else music.pause();
  }
  if (musicEnabled) {
    music.play().catch(error => {
      if (error.name === 'NotAllowedError') {
        player.dom.addEventListener('pointerdown', startMusic, { once: true });
      }
    });
  }
  btnAudio.addEventListener('click', toggleAudio);

  window.addEventListener('keydown', (e) => {
    if (e.repeat) return;
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
    if (e.code === 'KeyG' && !teleportDialog.open) {
      if (document.pointerLockElement) document.exitPointerLock();
      teleportDialog.showModal();
    } else if (e.code === 'KeyM') {
      toggleAudio();
    }
  });

  // 触屏设备显示虚拟摇杆
  if (touch) {
    touchControls.hidden = false;
    for (const [button, key] of [[btnUp, 'Space'], [btnDown, 'KeyC']]) {
      button.addEventListener('pointerdown', (e) => {
        if (!player.flyMode) {
          player.jump();
          return;
        }
        button.setPointerCapture(e.pointerId);
        player.keys.add(key);
      });
      button.addEventListener('lostpointercapture', () => player.keys.delete(key));
    }
    let joyId = null;
    const maxR = 38;
    const updateJoy = (cx, cy) => {
      const rect = joystick.getBoundingClientRect();
      const dx = cx - (rect.left + rect.width / 2);
      const dy = cy - (rect.top + rect.height / 2);
      const len = Math.hypot(dx, dy);
      const clamped = Math.min(len, maxR);
      const nx = len > 1e-4 ? (dx / len) * clamped : 0;
      const ny = len > 1e-4 ? (dy / len) * clamped : 0;
      joystickKnob.style.transform = `translate(${nx}px, ${ny}px)`;
      player.joyMove.set(nx / maxR, -ny / maxR);
    };
    joystick.addEventListener('pointerdown', (e) => {
      e.stopPropagation();
      if (player.tourActive) player.stopTour();
      joyId = e.pointerId;
      joystick.setPointerCapture(joyId);
      updateJoy(e.clientX, e.clientY);
    });
    joystick.addEventListener('pointermove', (e) => {
      if (e.pointerId === joyId) updateJoy(e.clientX, e.clientY);
    });
    const resetJoy = (e) => {
      if (e.pointerId !== joyId) return;
      joyId = null;
      joystickKnob.style.transform = 'translate(0px, 0px)';
      player.joyMove.set(0, 0);
    };
    joystick.addEventListener('pointerup', resetJoy);
    joystick.addEventListener('pointercancel', resetJoy);
  }

  let lastZone = '';
  return {
    updateHUD(zoneTitle, pos) {
      if (zoneTitle && zoneTitle !== lastZone) {
        lastZone = zoneTitle;
        zoneLabel.textContent = zoneTitle;
      }
      coordReadout.textContent = `X ${pos.x.toFixed(1)} · Y ${pos.y.toFixed(1)} · Z ${pos.z.toFixed(1)}`;
    },
    syncModeButtons,
  };
}
