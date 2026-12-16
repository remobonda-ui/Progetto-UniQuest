export const PLACEHOLDER = {
  skin: ['#ff4d4d', '#d90000', '#800000'],
  shirt: ['#4dff4d', '#00cc00', '#006600'],
  pants: ['#ffff4d', '#cccc00', '#666600'],
  details: ['#66b3ff', '#0066ff', '#002b80'],
  outline: ['#141018'],
}

const CANVAS_NOISE = 2

const toRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))

export function recolor(pixels, palette) {
  const swaps = Object.entries(PLACEHOLDER).flatMap(([region, shades]) =>
    shades.map((hex, i) => ({ from: toRgb(hex), to: toRgb(palette[region][i]) })),
  )
  for (let i = 0; i < pixels.length; i += 4) {
    if (pixels[i + 3] === 0) continue
    const swap = swaps.find(({ from }) =>
      from.every((channel, k) => Math.abs(channel - pixels[i + k]) <= CANVAS_NOISE),
    )
    if (swap) pixels.set(swap.to, i)
  }
}