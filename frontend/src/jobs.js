const estados = {
  PENDING: "En cola",
  PROCESSING: "Procesando",
  RETRYING: "Reintentando",
}

async function leerJSON(response) {
  const data = await response.json().catch(() => ({}))
  if (!response.ok || data.error) {
    const detalle = Array.isArray(data.detail) ? data.detail[0]?.msg : data.detail
    throw new Error(data.error || detalle || "Error del servidor (" + response.status + ")")
  }
  return data
}

export async function procesar(file, opciones, actualizar) {
  // Cada imagen tiene su propio UUID, aunque se hayan seleccionado varias juntas.
  const body = new FormData()
  body.set("file", file)
  for (const [campo, valor] of opciones) {
    if (valor !== "") body.set(campo, valor)
  }

  // Acotamos la espera del navegador. El trabajo puede continuar en el servidor.
  const signal = AbortSignal.timeout(120_000)
  const respuesta = await fetch("/jobs", { method: "POST", body, signal })
  const { job_id } = await leerJSON(respuesta)
  if (!job_id) throw new Error("Falta el identificador del trabajo")
  actualizar({ estado: "En cola", id: job_id })

  // Esperamos a que termine cada consulta antes de iniciar la siguiente.
  while (true) {
    await new Promise(resolve => setTimeout(resolve, 2000))
    const result = await fetch("/jobs/" + job_id, { cache: "no-store", signal })
    if (result.ok && result.headers.get("content-type")?.startsWith("image/")) {
      const imagen = await result.blob()
      const extension = imagen.type.split("/")[1]
      return {
        estado: "Lista",
        url: URL.createObjectURL(imagen),
        nombre: file.name.replace(/\.[^.]+$/, "") + "." + extension,
        bytes: imagen.size,
      }
    }

    // Un trabajo fallido también devuelve HTTP 200, pero con un error en JSON.
    const { status } = await leerJSON(result)
    if (!estados[status]) throw new Error("Respuesta inesperada del servidor")
    actualizar({ estado: estados[status] })
  }
}
