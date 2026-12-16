import './intro.css';

// 开通日期见莫斯科地铁年表 https://www.mosmetro.ru/about/history
export async function showIntro(loadMainHall, drawFirstFrame) {
  const intro = document.getElementById('station-intro');
  const video = document.getElementById('intro-video');
  const cards = intro.querySelectorAll('article');
  const skip = document.getElementById('intro-skip');
  const pause = document.getElementById('intro-pause');
  const audio = document.getElementById('intro-audio');
  const status = document.getElementById('intro-status');
  const shot = document.getElementById('intro-shot');
  const clock = document.getElementById('intro-clock');
  const track = intro.querySelector('.film-track i');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const shots = ['四柱厅下行', '纪念章厅与通廊', '左转上站台', '红星厅回转', '穿越柱廊', '轨道翻滚', '南端列宁像'];
  // 128 BPM，每 16 拍换一幕。影片还未载入时也用相同节奏。
  const chapter = 16 * 60 / 128;
  const duration = shots.length * chapter;
  let musicEnabled = true;
  let index = -1;
  let timer;
  let finish;
  const story = new Promise(resolve => { finish = resolve; });

  function showTime(seconds) {
    const current = Math.min(shots.length - 1, Math.floor(seconds / chapter));
    if (index !== current) {
      index = current;
      cards.forEach((card, i) => { card.hidden = i !== index; });
      shot.textContent = '0' + (index + 1) + '  /  ' + shots[index];
    }
    track.style.transform = 'scaleX(' + seconds / duration + ')';
    clock.textContent = '00:' + String(Math.floor(seconds)).padStart(2, '0') + ' / 00:' + duration;
  }

  function endStory() {
    clearInterval(timer);
    video.pause();
    audio.hidden = true;
    pause.hidden = true;
    skip.hidden = true;
    finish();
  }

  // 禁止自动播放、弱网卡住或视频不可用时，保留封面和可读的定时介绍。
  let seconds = 0;
  let paused = false;
  let lastChange = performance.now();
  function update() {
    const now = performance.now();
    if (paused) return;
    if (video.currentTime > seconds) {
      seconds = video.currentTime;
      lastChange = now;
    } else if (now - lastChange > 4000 || video.error) {
      video.pause();
      seconds = Math.min(duration, seconds + 0.2);
    }
    showTime(seconds);
    if (seconds >= duration) endStory();
  }

  intro.hidden = false;
  showTime(0);
  skip.onclick = endStory;
  video.onended = () => {
    showTime(duration);
    endStory();
  };
  function toggleMusic() {
    musicEnabled = video.muted;
    video.muted = !musicEnabled;
    if (!paused && video.paused && !video.error) video.play().catch(() => {});
  }
  function onKey(event) {
    if (!event.repeat && !audio.hidden && event.code === 'KeyM') toggleMusic();
  }
  audio.onclick = toggleMusic;
  window.addEventListener('keydown', onKey);
  video.onvolumechange = () => {
    audio.textContent = video.muted ? '开启音乐' : '关闭音乐';
    audio.setAttribute('aria-pressed', String(!video.muted));
  };
  // 浏览器拦截有声播放时继续静音放映，保留用户主动打开声音的入口。
  video.muted = false;
  video.play().catch(async error => {
    if (audio.hidden || paused) return;
    if (error.name === 'NotAllowedError') {
      video.muted = true;
      await video.play().catch(() => { lastChange = -Infinity; });
    } else {
      lastChange = -Infinity;
    }
  });
  timer = setInterval(update, 200);
  pause.onclick = () => {
    paused = !paused;
    pause.setAttribute('aria-label', paused ? '继续介绍' : '暂停介绍');
    pause.classList.toggle('paused', paused);
    if (paused) video.pause();
    else {
      lastChange = performance.now();
      video.currentTime = seconds;
      video.play().catch(() => { lastChange = -Infinity; });
    }
  };

  status.textContent = '主站载入中 · 0%';
  try {
    await loadMainHall((label, fraction) => {
      status.textContent = fraction < 1
        ? '主站载入中 · ' + Math.floor(fraction * 100) + '%'
        : '正在准备起始画面';
    });
    drawFirstFrame();
    await new Promise(requestAnimationFrame);
    status.textContent = '主站已就绪';
    skip.textContent = '进入漫游';
    await story;
    if (!reduced) {
      await intro.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 550, easing: 'ease-in-out' }).finished;
    }
    return musicEnabled;
  } finally {
    clearInterval(timer);
    window.removeEventListener('keydown', onKey);
    video.pause();
    intro.remove();
  }
}
