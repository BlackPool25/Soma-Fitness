/** Decode + resize + re-encode an image entirely in the browser (drops EXIF, bounds upload size). */
async function compressToJpeg(file: File, maxDim: number, quality: number): Promise<{ blob: Blob; dataUrl: string }> {
  const dataUrl = await new Promise<string>((resolve, reject) => {
    const r = new FileReader()
    r.onload = () => resolve(String(r.result))
    r.onerror = () => reject(new Error('Could not read image'))
    r.readAsDataURL(file)
  })
  const img = await new Promise<HTMLImageElement>((resolve, reject) => {
    const i = new Image()
    i.onload = () => resolve(i)
    i.onerror = () => reject(new Error('Could not decode this image. Use a JPEG, PNG or WebP photo.'))
    i.src = dataUrl
  })
  const scale = Math.min(1, maxDim / Math.max(img.width, img.height))
  const canvas = document.createElement('canvas')
  canvas.width = Math.max(1, Math.round(img.width * scale))
  canvas.height = Math.max(1, Math.round(img.height * scale))
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new Error('Canvas is not available in this browser')
  ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
  const out = canvas.toDataURL('image/jpeg', quality)
  const blob = await new Promise<Blob>((resolve, reject) => {
    canvas.toBlob((b) => (b ? resolve(b) : reject(new Error('Could not compress image'))), 'image/jpeg', quality)
  })
  return { blob, dataUrl: out }
}

/** Data URL for AI meal-photo parsing (keeps original as fallback if a browser cannot decode it). */
export async function compressImage(file: File, maxDim = 1024, quality = 0.82): Promise<string> {
  try {
    return (await compressToJpeg(file, maxDim, quality)).dataUrl
  } catch {
    return await new Promise<string>((resolve, reject) => {
      const r = new FileReader()
      r.onload = () => resolve(String(r.result))
      r.onerror = () => reject(new Error('Could not read image'))
      r.readAsDataURL(file)
    })
  }
}

/** Compressed JPEG File for verified uploads (progress photos). */
export async function compressImageFile(file: File, maxDim = 1600, quality = 0.85): Promise<File> {
  const { blob } = await compressToJpeg(file, maxDim, quality)
  const base = (file.name || 'photo').replace(/\.[^.]+$/, '') || 'photo'
  return new File([blob], `${base}.jpg`, { type: 'image/jpeg' })
}
