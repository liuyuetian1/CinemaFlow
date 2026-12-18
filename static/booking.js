// 仅用于即时反馈，所有价格、时限和余座状态仍由 MySQL 校验。
const clock = document.querySelector('[data-seconds]');
if (clock) {
  const until = Date.now() + Number(clock.dataset.seconds) * 1000;
  function tick() {
    const seconds = Math.max(0, Math.ceil((until - Date.now()) / 1000));
    clock.textContent = seconds ? '剩余支付时间　' + Math.floor(seconds / 60) + ' 分 ' + (seconds % 60) + ' 秒' : '支付时间已结束，请刷新订单';
    if (seconds) setTimeout(tick, 1000);
    else document.querySelector('button[value="pay"]').disabled = true;
  }
  tick();
}
