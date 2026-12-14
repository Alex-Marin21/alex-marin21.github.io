const $ = (id) => document.getElementById(id);
const toggle = $('toggle'), message = $('message');
const picture = $('picture').getContext('2d', { willReadFrequently: true });
const overlay = $('edges').getContext('2d');
let edges;

function store(text) {
  const image = picture.getImageData(0, 0, 1600, 900);
  edges ??= findEdges(image);
  hide(image, edges, text);
  picture.putImageData(image, 0, 0);
}

// All edges in blue, the pixels that carry the text as pink dots.
function drawEdges(pixels) {
  const layer = overlay.createImageData(1600, 900);
  new Uint32Array(layer.data.buffer).fill(0xff3a1034); // plum, as ABGR
  for (const i of edges) layer.data.set([126, 160, 190, 255], i);
  overlay.putImageData(layer, 0, 0);
  overlay.fillStyle = '#ff7db5';
  for (const i of pixels) overlay.fillRect((i / 4) % 1600 - 2, Math.floor(i / 4 / 1600) - 2, 5, 5);
}

function show(reading) {
  document.body.classList.toggle('reading', reading);
  toggle.setAttribute('aria-pressed', reading);
  toggle.textContent = reading ? 'Show the picture' : 'Read the message';
}

toggle.addEventListener('click', () => {
  if (document.body.classList.contains('reading')) return show(false);
  try {
    const { text, pixels } = read(picture.getImageData(0, 0, 1600, 900), edges);
    drawEdges(pixels);
    message.textContent = `“${text}”`;
    $('own').hidden = false;
    show(true);
  } catch {
    // Some privacy browsers add noise to canvas pixels, which destroys the text.
    message.textContent = 'Your browser changes picture data to protect your privacy, so the message can’t be read here. Try it in another browser.';
  }
});

$('own').addEventListener('submit', (event) => {
  event.preventDefault();
  store($('text').value);
  event.target.reset();
  show(false);
  message.textContent = 'Your text is in the picture now. It never left your browser.';
  toggle.focus();
});

toggle.disabled = true;
const city = new Image();
city.onload = () => {
  picture.drawImage(city, 0, 0, 1600, 900);
  store('Hi, I’m Alex. If you can read this, the trick worked. I’m looking for a software internship, so say hello.');
  drawEdges([]);
  $('detail').getContext('2d').drawImage($('edges'), 455, 185, 420, 264, 0, 0, 700, 440);
  toggle.disabled = false;
};
city.src = CITY;
