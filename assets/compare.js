export default function render({parentElement, data}) {
  const stage = parentElement.querySelector('.compare');
  const [base, overlay] = stage.querySelectorAll('img');
  const range = stage.querySelector('input');
  base.src = data.current;
  overlay.src = data.original;
  stage.querySelector('b').textContent = 'Version ' + data.version;
  const slide = () => stage.style.setProperty('--split', range.value + '%');
  range.oninput = slide;
  slide();
}
