const MELODIES = {
  pausa: [523, 659, 784],
  fine: [784, 659, 523, 1047],
  colpo: [392, 523, 659],
  vittoria: [523, 659, 784, 1047],
  badge: [659, 784, 988, 1319],
}

let audio = null

export function unlockSound() {
  try {
    audio ??= new AudioContext()
    if (audio.state === 'suspended') audio.resume()
  } catch {}
}

export function playAlarm(kind) {
  if (!MELODIES[kind]) return
  try {
    unlockSound()
    if (!audio) return
    MELODIES[kind].forEach((frequency, index) => {
      const note = audio.createOscillator()
      const volume = audio.createGain()
      note.type = 'square'
      note.frequency.value = frequency
      volume.gain.value = 0.05
      note.connect(volume).connect(audio.destination)
      const start = audio.currentTime + index * 0.14
      note.start(start)
      note.stop(start + 0.12)
    })
  } catch {}
}

export function askNotifications() {
  if ('Notification' in window && Notification.permission === 'default') Notification.requestPermission()
}

export function notify(title, body) {
  if (!document.hidden || !('Notification' in window) || Notification.permission !== 'granted') return
  const notification = new Notification(title, { body })
  notification.onclick = () => window.focus()
}