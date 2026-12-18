const picker = document.querySelector('#poster');
const preview = document.querySelector('#poster-preview');
const placeholder = document.querySelector('#poster-empty');
const original = preview.getAttribute('src');
let selectedUrl;

function displayPoster(url) {
  preview.hidden = !url;
  placeholder.hidden = Boolean(url);
  if (url) preview.src = url;
  else preview.removeAttribute('src');
}

picker.addEventListener('change', () => {
  if (selectedUrl) URL.revokeObjectURL(selectedUrl);
  selectedUrl = null;
  const file = picker.files[0];
  picker.setCustomValidity('');
  displayPoster(original);
  if (!file) return;
  if (file.size > 5 * 1024 * 1024 || !/\.(jpe?g|png|webp)$/i.test(file.name)) {
    picker.setCustomValidity('请选择不超过 5 MB 的 JPG、PNG 或 WebP 图片。');
    picker.reportValidity();
    return;
  }
  selectedUrl = URL.createObjectURL(file);
  displayPoster(selectedUrl);
});

preview.addEventListener('error', () => {
  if (!selectedUrl || preview.src !== selectedUrl) return;
  picker.setCustomValidity('无法读取这张图片，请重新选择。');
  picker.reportValidity();
  displayPoster(original);
});
