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
  // Cada archivo tiene su propio UUID, aunque se hayan seleccionado varias juntas.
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
    const tipo = result.headers.get("content-type") || ""
    const docx = tipo.startsWith("application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    const pdf = tipo.startsWith("application/pdf")
    if (result.ok && (tipo.startsWith("image/") || docx || pdf)) {
      const archivo = await result.blob()
      const extension = docx ? "docx" : archivo.type.split("/")[1]
      return {
        estado: "Lista",
        miniatura: !pdf && !docx && extension !== "tiff",
        url: URL.createObjectURL(archivo),
        nombre: file.name.replace(/\.[^.]+$/, "") + "." + extension,
        bytes: archivo.size,
      }
    }

    // Un trabajo fallido también devuelve HTTP 200, pero con un error en JSON.
    const { status } = await leerJSON(result)
    if (!estados[status]) throw new Error("Respuesta inesperada del servidor")
    actualizar({ estado: estados[status] })
  }
}
