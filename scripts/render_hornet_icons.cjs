// Renders the Asian Hornet Tracker's icons from distribution/icons-hornets/icon.svg.
// Run from the repository root after changing the drawing: node scripts/render_hornet_icons.cjs
const fs = require('node:fs')
const sharp = require('sharp')

const GREEN = '#17452b'
const svg = fs.readFileSync('distribution/icons-hornets/icon.svg', 'utf8')
// Android draws the background itself and masks the foreground, so the foreground is the drawing
// without its green square, small enough for the two dots to stay inside the 66dp safe circle.
const bare = svg.replace(`<rect width="1024" height="1024" fill="${GREEN}"/>`, '')
const CANVAS = 432 // 108dp at xxxhdpi
const ART = 280
const clear = { r: 0, g: 0, b: 0, alpha: 0 }

// Always rasterise at the drawing's own 1024px and shrink the pixels: rendering the SVG straight at a
// smaller size leaves the curve's non-scaling stroke at full width.
const master = async (source) => sharp(await sharp(Buffer.from(source)).png().toBuffer())

async function main() {
  if (bare === svg) throw new Error('background square not found in icon.svg')
  // The App Store refuses an icon with an alpha channel.
  await (await master(svg)).flatten({ background: GREEN }).removeAlpha().png().toFile('ios/HornetTracker/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png')
  // Play takes the listing icon from the console, not from the bundle: upload this file there.
  await (await master(svg)).resize(512, 512).png().toFile('distribution/icons-hornets/play-icon-512.png')
  const pad = (CANVAS - ART) / 2
  await (await master(bare))
    .resize(ART, ART)
    .extend({ top: pad, bottom: pad, left: pad, right: pad, background: clear })
    .png()
    .toFile('android/hornets/src/main/res/drawable-xxxhdpi/ic_launcher_foreground.png')
}

main().catch((error) => {
  console.error(error)
  process.exit(1)
})
