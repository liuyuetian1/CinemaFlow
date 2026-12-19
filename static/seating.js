// 网页与离线示例共用这个面板。推荐只是代勾复选框，用户仍须提交订单。
function mountSeating(form) {
  const map = form.querySelector('.seats');
  const panel = form.querySelector('[data-finder]');
  const summary = form.querySelector('output');
  const submit = form.querySelector('button[type=submit]');
  const seats = [...map.querySelectorAll('input[name=seat]')].map(input => ({
    input, row: Number(input.dataset.row), col: Number(input.dataset.col),
    available: !input.disabled, type: input.dataset.type
  }));
  panel.innerHTML = `
    <div class="stub-title"><h2>同行选座</h2><button type="button" class="plain">清空</button></div>
    <div class="preferences">
      <label>同行人数<select aria-label="同行人数"></select></label>
      <label>偏好区域<select aria-label="偏好区域">
        <option value="front">前排</option><option selected value="middle">中排</option>
        <option value="back">后排</option>
      </select></label>
    </div>
    <button type="button" class="outline">帮我找座</button>
    <p role="status"></p>`;
  const [count, zone] = panel.querySelectorAll('select');
  const groupSize = Number(form.dataset.groupSize || 2);
  for (let n = 1; n <= 12; n++) count.add(new Option(n + ' 人', n, n === groupSize, n === groupSize));
  const [clear, suggest] = panel.querySelectorAll('button');
  const hint = panel.querySelector('p');
  let groups = [], index = 0;
  function reset() {
    groups = [];
    index = 0;
    suggest.disabled = false;
    suggest.textContent = '帮我找座';
    hint.textContent = '可手选。找座将替换已选座位，优先靠中并尽量不留单座。';
  }
  function refresh() {
    const chosen = seats.filter(s => s.input.checked);
    const cents = chosen.reduce((sum, s) => sum + Number(s.input.dataset.cents), 0);
    const labels = chosen.map(s => s.row + '排' + s.col + '座').join('、');
    if (submit) submit.disabled = !chosen.length || chosen.length > 12;
    clear.disabled = !chosen.length;
    summary.textContent = chosen.length > 12 ? '最多选择 12 座' :
      chosen.length ? labels + '\n' + chosen.length + ' 张　¥' + (cents / 100).toFixed(2) : '请选择座位';
  }
  suggest.onclick = () => {
    if (!groups.length) groups = findGroups(seats, Number(count.value), zone.value);
    if (!groups.length) {
      hint.textContent = '没有符合人数的普通连座。已保留原选择，可减少人数或手动分开选。';
      return;
    }
    const group = groups[index];
    for (const seat of seats) seat.input.checked = group.block.includes(seat);
    const location = group.offset === 0 ? '正对中线' :
      (group.offset < 0 ? '偏左 ' : '偏右 ') + Math.abs(group.offset) + ' 座';
    hint.textContent = '第 ' + group.row + ' 排 · ' + location +
      (group.singles ? ' · 会留下 ' + group.singles + ' 个单座' : ' · 不留新单座');
    index = (index + 1) % groups.length;
    suggest.textContent = groups.length === 1 ? '仅此一组' : '换一组';
    suggest.disabled = groups.length === 1;
    refresh();
    const scroll = map.parentElement;
    const first = group.block[0].input.getBoundingClientRect();
    const last = group.block.at(-1).input.getBoundingClientRect();
    scroll.scrollLeft += (first.left + last.right - scroll.clientWidth) / 2 -
                         scroll.getBoundingClientRect().left;
  };
  clear.onclick = () => {
    for (const seat of seats) seat.input.checked = false;
    reset();
    refresh();
  };
  count.onchange = zone.onchange = reset;
  map.onchange = () => { reset(); refresh(); };
  window.addEventListener('pageshow', refresh, { once: true });
  reset();
  refresh();
}
document.querySelectorAll('.auditorium').forEach(mountSeating);
