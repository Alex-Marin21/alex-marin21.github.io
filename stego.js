// One bit of text per edge pixel, in the lowest bit of the blue channel.
// Edges are found in red only, so writing the text never moves the edges.
const HEADER = 16; // the first 16 edge pixels hold the text length in bytes

function findEdges({ data, width, height }) {
  const edges = [];
  for (let y = 1; y < height - 1; y++) {
    for (let x = 1; x < width - 1; x++) {
      const i = (y * width + x) * 4;
      const slope = Math.abs(data[i + 4] - data[i - 4]) + Math.abs(data[i + width * 4] - data[i - width * 4]);
      if (slope > 90) edges.push(i);
    }
  }
  return edges;
}

const capacity = (edges) => Math.min(65535, Math.max(0, Math.floor((edges.length - HEADER) / 8)));

// The text is spread evenly over the whole picture.
function textPixels(edges, bytes) {
  const step = Math.floor((edges.length - HEADER) / (bytes * 8));
  return Array.from({ length: bytes * 8 }, (_, n) => edges[HEADER + n * step]);
}

function hide(image, edges, text) {
  const bytes = new TextEncoder().encode(text);
  if (!bytes.length || bytes.length > capacity(edges)) throw new RangeError('Text does not fit');
  const write = (i, bit) => { image.data[i + 2] = (image.data[i + 2] & 254) | bit; };
  for (let n = 0; n < HEADER; n++) write(edges[n], (bytes.length >> (HEADER - 1 - n)) & 1);
  textPixels(edges, bytes.length).forEach((i, n) => write(i, (bytes[n >> 3] >> (7 - (n % 8))) & 1));
}

// Throws when the pixels do not hold a valid text.
function read(image, edges) {
  const bit = (i) => image.data[i + 2] & 1;
  let length = 0;
  for (let n = 0; n < HEADER; n++) length = (length << 1) | bit(edges[n]);
  if (!length || length > capacity(edges)) throw new RangeError('No text found');
  const bytes = new Uint8Array(length);
  const pixels = textPixels(edges, length);
  pixels.forEach((i, n) => { bytes[n >> 3] = (bytes[n >> 3] << 1) | bit(i); });
  return { text: new TextDecoder('utf-8', { fatal: true }).decode(bytes), pixels };
}
