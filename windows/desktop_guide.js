// Local, read-only walkthrough. Guide navigation never invokes an academic operation.
;(() => {
  const firstVisit = __FIRST_GUIDE__;
  const topics = [
    ['账号与批次', '从本学期的批次开始', '在左侧填写学号和密码，点「获取」读取当前批次，再确认学期和开放时间。', '第一次使用时先看完这几步。教程不会登录、发信或提交选课。', 'account', '打开账号设置'],
    ['查询与加课', '先选课程，再核对教学班', '在「课程查询」选择课程类别，输入课程名后查询。查看教师、上课时间和余量，勾选后加入列表。', '同名课程可能属于不同教学班。也可以在列表底部手动填写教学班 ID 和类别。', 'query', '去查询课程'],
    ['定时与模式', '决定何时开始', '在左侧选择运行模式。需要定时时选择未来的日期和时间，并让电脑保持唤醒、客户端保持打开。', '开始前再核对一次列表和批次。点击开始会执行真实任务，点击停止后仍需等待已发出的请求返回。', 'timing', '打开定时设置'],
    ['高峰增强', '按需设置高峰时段', '在「高峰增强」里启用后，填写每小时的起止分钟和倍数。只接受 0 到 59 的整数分钟。', '例如，58 到 02 会跨过整点。没有特殊需要时可保持关闭。请遵守学校的选课规则。', 'peak', '打开高峰增强'],
    ['邮箱提醒', '在这里填写邮箱授权码', '展开左侧「邮箱提醒」，填写完整的 QQ 邮箱地址及其 SMTP 授权码。授权码由邮箱的账户设置生成，请勿填写邮箱登录密码。', '两项都填好后，确认选课成功才会发信。通知失败不影响选课结果，请优先查看已选课程。', 'email', '打开邮箱提醒'],
    ['已选与退选', '断网时先核对结果', '出现「待核对」时，保持窗口打开，切回操作时的批次，在「已选课程」里点刷新。核实课程后再决定是否继续。', '退选前核对教师和教学班。关闭窗口会清除本次核对记录，重开后请先查已选。顶部「我的课表」可查看已排与未排课程。', '', ''],
    ['配置与日志', '保存计划，随时回看', '配置文件会保留课程和设置。下次加载后请重新填登录密码和邮箱授权码，再核对定时时间。旧版文件可能含明文凭据，请勿分享。', '底部日志可以放大和清空。以后点右上角「帮助与教程」可以按功能查阅或重看引导。', 'config', '打开配置']
  ];
// Every target is real. Only the overlay receives clicks during the walkthrough.
  const steps = [
    ['#desktop-account-panel', '填写账号', '在这里输入学号和密码。教程中点高亮区域或「下一步」即可继续，不会登录或提交选课。'],
    ['button[onclick="fetchBatches()"]', '获取本学期的批次', '点击「获取」更新批次和课程类别。选课前核对学期和开放时间。'],
    ['.qbar', '查询课程', '在这里选择类别、输入课程名，再点「查询」。可以筛选有余量的课程。', 'query'],
    ['button[onclick="addSelected()"]', '加入抢课列表', '勾选目标教学班后，用这个按钮加入列表。加入列表不会提交选课。', 'query'],
    ['.tab[data-tab="grab"]', '核对教学班', '切到「抢课列表」检查课程、教学班 ID 和批次，也可以在底部手动添加。', 'grab'],
    ['#desktop-timing-panel .du-options', '选择开始时间', '默认立即开始。选「定时开始」可指定将来的时间，记得保持电脑唤醒、窗口打开。'],
    ['#desktop-mode-panel .du-options', '选择运行模式', '先用默认模式即可。按需调整间隔，并遵守学校的选课规则。'],
    ['.du-section[data-section="peak"]', '按需设置高峰增强', '右侧开关可以启用增强。起止分钟可跨整点，没有特殊需要时保持关闭即可。'],
    ['#eauth', '填写邮箱授权码', '想收到成功提醒，在上方填 QQ 邮箱，在框内填 SMTP 授权码。两项都可以留空。'],
    ['#btnStart', '确认后再开始', '核对列表、批次和时间。退出教程后点击这里才会执行真实任务。旁边的「停止」可中止任务。'],
    ['button[onclick="openSelected()"]', '核对结果与退选', '断网后先在这里刷新已选，确认结果再操作。退选前核对教学班，旁边可查看课表。'],
    ['#desktopGuide', '随时回来查看', '这里能重看引导，还可查阅各项设置、配置保存和运行日志。点击「完成」回到原来的界面。']
  ];
  const modal = document.createElement('dialog');
  modal.id = 'desktopWalkthrough';
  modal.setAttribute('aria-labelledby', 'walkTitle');
  modal.setAttribute('aria-describedby', 'walkBody');
  modal.innerHTML = '<button type="button" id="walkFocus" tabindex="-1"></button>' +
    '<section id="walkCard"><header><strong id="walkHeading">帮助与教程</strong><button type="button" id="walkExit"></button></header>' +
    '<div class="walkLayout"><nav aria-label="功能目录"></nav><article>' +
    '<div id="walkStep"></div><h2 id="walkTitle" tabindex="-1"></h2><p id="walkBody"></p>' +
    '<div id="walkNote"></div></article></div>' +
    '<footer><button type="button" id="walkBack"></button><button type="button" id="walkNext"></button></footer></section>';
  document.body.appendChild(modal);
  const field = id => modal.querySelector('#walk' + id);
  const nav = modal.querySelector('nav');
  const frame = field('Focus'), card = field('Card');
  const sidebar = document.querySelector('.du-shell .left');
  let step = 0, guided = false, marked = !firstVisit, previous;
  for (const [index, item] of topics.entries()) {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = item[0];
    button.onclick = () => render(index);
    nav.appendChild(button);
  }
  function remember() {
    previous = {
      panels: [...sidebar.querySelectorAll('.du-toggle')].map(el => [el, el.getAttribute('aria-expanded')]),
      scroll: sidebar.scrollTop,
      active: document.querySelector('.tab.on'),
      tables: [...document.querySelectorAll('.tablewrap')].map(el => [el, el.scrollLeft, el.scrollTop])
    };
  }
  function restore() {
    if (!previous) return;
    for (const [control, state] of previous.panels) {
      if (control.getAttribute('aria-expanded') !== state) control.click();
    }
    if (!previous.active.classList.contains('on')) previous.active.click();
    sidebar.scrollTop = previous.scroll;
    for (const [table,x,y] of previous.tables) table.scrollTo(x,y);
    previous = null;
  }
  function position() {
    if (!modal.open || !guided) return;
    const [selector,,,tab] = steps[step];
    if (tab) {
      const next = document.querySelector('.tab[data-tab="' + tab + '"]');
      if (!next.classList.contains('on')) next.click();
    }
    const el = document.querySelector(selector);
    const section = el.closest('.du-section');
    if (section) {
      const toggle = section.querySelector('.du-toggle');
      if (toggle.getAttribute('aria-expanded') !== 'true') toggle.click();
      section.scrollIntoView({block:'nearest', behavior:'instant'});
    }
    const r = el.getBoundingClientRect(), pad = 5;
    const x = r.left - pad, y = r.top - pad, w = r.width + 2*pad, h = r.height + 2*pad;
    const cx = x+w/2, cy = y+h/2;
    const rect = (element, left, top) => {
      element.style.left = left + 'px';
      element.style.top = top + 'px';
    };
    frame.dataset.target = selector;
    rect(frame, x, y);
    frame.style.width = w + 'px';
    frame.style.height = h + 'px';
    const gap = 19, margin = 16, cw = card.offsetWidth, ch = card.offsetHeight;
    const clamp = (v,a,b) => Math.max(a,Math.min(v,b));
    const left = clamp(cx - cw/2, margin, innerWidth - cw - margin);
    const top = clamp(cy - ch/2, margin, innerHeight - ch - margin);
    const side = [
      ['right', x+w+gap, top], ['left', x-gap-cw, top],
      ['below', left, y+h+gap], ['above', left, y-gap-ch]
    ];
    if (!section && r.top < innerHeight * 0.35) side.unshift(side.splice(2,1)[0]);
    const [direction, px, py] = side.find(([,a,b]) =>
      a >= margin && b >= margin && a+cw <= innerWidth-margin && b+ch <= innerHeight-margin
    ) || side[0];
    rect(card, px, py);
    card.dataset.placement = direction;
    card.style.setProperty('--point-y', clamp(cy-py,22,ch-22) + 'px');
    card.style.setProperty('--point-x', clamp(cx-px,22,cw-22) + 'px');
  }
  function render(index) {
    step = index;
    const [label, title, body, note, target] = guided ? steps[step] : topics[step];
    modal.classList.toggle('guided', guided);
    nav.hidden = guided;
    frame.hidden = !guided;
    [...nav.children].forEach((button,i) => button.setAttribute('aria-current', String(i === step)));
    field('Step').textContent = guided ? (step+1) + ' / ' + steps.length : label;
    field('Heading').textContent = guided ? '新手引导' : '帮助与教程';
    field('Title').textContent = title;
    field('Body').textContent = body;
    field('Note').hidden = guided;
    field('Note').textContent = guided ? '' : note;
    field('Exit').textContent = guided ? '跳过教程' : '关闭';
    field('Back').textContent = guided ? '上一步' : '重看教程';
    field('Back').disabled = guided && !step;
    field('Next').textContent = guided ? (step === steps.length - 1 ? '完成' : '下一步') : topics[step][5];
    field('Next').hidden = !guided && !target;
    frame.setAttribute('aria-label', title + '，' + field('Next').textContent);
    if (modal.open) {
      position();
      field('Title').focus({preventScroll:true});
    }
  }
  function open(tour) {
    if (tour) remember();
    guided = tour;
    render(0);
    if (!modal.open) modal.showModal();
    position();
    field('Title').focus({preventScroll:true});
  }
  function close() {
    modal.close();
    restore();
    if (!marked) {
      marked = true;
      callApi('finish_guide').then(result => {
        if (!result?.ok) {
          marked = false;
          appLog('教程进度保存失败，下次打开仍会显示引导。');
        }
      });
    }
  }
  field('Exit').onclick = close;
  modal.oncancel = event => { event.preventDefault(); close(); };
  field('Back').onclick = () => guided ? render(step - 1) : open(true);
  field('Next').onclick = () => {
    if (guided) {
      if (step === steps.length - 1) close();
      else render(step + 1);
      return;
    }
    const target = topics[step][4];
    close();
    if (target === 'query') {
      document.querySelector('.tab[data-tab="query"]').click();
      document.getElementById('qkw').focus();
    } else if (target) window.showDesktopSection(target);
  };
  frame.onclick = () => field('Next').click();
  modal.addEventListener('keydown', event => {
    if (event.key === 'Escape') event.stopPropagation();
    if (!guided || event.repeat) return;
    if (event.key === 'ArrowRight' || (event.key === 'Enter' && event.target === field('Title'))) {
      event.preventDefault();
      field('Next').click();
    } else if (event.key === 'ArrowLeft' && step) {
      event.preventDefault();
      render(step-1);
    }
  });
  window.addEventListener('resize', position);
  new ResizeObserver(position).observe(card);
  window.openDesktopGuide = () => open(false);
  if (firstVisit) open(true);
})();
