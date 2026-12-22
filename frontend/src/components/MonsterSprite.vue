<script setup>
import { ref, watch } from 'vue'
import { recolor } from '../game/palette'

const urls = import.meta.glob('../assets/monsters/**/*.png', {
  eager: true,
  query: '?url',
  import: 'default',
})

const props = defineProps({
  sprite: { type: String, required: true },
  palette: { type: Object, default: null },
  scale: { type: Number, default: 2 },
  alt: { type: String, default: '' },
})

const canvas = ref(null)

watch(
  () => [props.sprite, props.palette, props.scale],
  async (_, __, onCleanup) => {
    let stale = false
    onCleanup(() => (stale = true))

    const image = new Image()
    image.src = urls[`../assets/monsters/${props.sprite}.png`]
    await image.decode()
    if (stale) return

    const { width, height } = image
    const el = canvas.value
    el.width = width
    el.height = height
    el.style.width = `${width * props.scale}px`
    el.style.height = `${height * props.scale}px`

    const ctx = el.getContext('2d')
    ctx.drawImage(image, 0, 0)
    if (!props.palette) return
    const data = ctx.getImageData(0, 0, width, height)
    recolor(data.data, props.palette)
    ctx.putImageData(data, 0, 0)
  },
  { immediate: true, deep: true },
)
</script>

<template>
  <canvas ref="canvas" role="img" :aria-label="alt" class="[image-rendering:pixelated]" />
</template>