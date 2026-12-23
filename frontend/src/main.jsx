import React, { useState } from "react"
import { createRoot } from "react-dom/client"
import { ArrowRight, Download, Images, Layers, LoaderCircle, Plus, SlidersHorizontal, X } from "lucide-react"
import { procesar } from "./jobs"
import "./style.css"

const formatos = ["Original", "JPEG", "PNG", "WEBP"]
const tamano = bytes => (bytes / 1_000_000).toLocaleString("es", {
  maximumFractionDigits: 3,
}) + " MB"

function Ajustes() {
  const [formato, cambiarFormato] = useState("Original")
  const [proporcion, conservar] = useState(true)
  const png = formato === "PNG"
  const [nivel, ajustar] = useState(85)

  return <>
    <h2><SlidersHorizontal /> Ajustes de salida</h2>
    <fieldset>
      <legend>Formato</legend>
      <div className="formatos">
        {formatos.map(tipo => (
          <button type="button" key={tipo} aria-pressed={tipo === formato}
            onClick={() => {
              cambiarFormato(tipo)
              ajustar(tipo === "PNG" ? 6 : tipo === "WEBP" ? 80 : 85)
            }}>{tipo}</button>
        ))}
      </div>
    </fieldset>
    {/* En modo Original el servidor elige la compresión según cada archivo. */}
    {formato !== "Original" && <>
      <input type="hidden" name="output_format" value={formato} />
      <label>{png ? "Compresión" : "Calidad"} <output>{nivel}</output>
        <input type="range" name={png ? "compress_level" : "quality"}
          min={png ? 0 : 1} max={png ? 9 : formato === "JPEG" ? 95 : 100}
          value={nivel} onChange={event => ajustar(Number(event.target.value))} />
      </label>
    </>}
    <div className="dimensiones">
      <label>Ancho (px)<input type="number" min="1" max="10000" name="width" placeholder="Auto" /></label>
      <label>Alto (px)<input type="number" min="1" max="10000" name="height" placeholder="Auto" /></label>
    </div>
    <label className="check">
      <input type="checkbox" checked={proporcion} onChange={e => conservar(e.target.checked)} />
      Mantener proporciones
    </label>
    <input type="hidden" name="keep_aspect_ratio" value={String(proporcion)} />
  </>
}

function App() {
  const [archivos, cambiarArchivos] = useState([])
  const [arrastrando, resaltar] = useState(false)
  const pendientes = archivos.filter(item => item.estado === "Preparada")
  // Si ya terminó el lote, permite volver a usar los originales con otros ajustes.
  const lote = pendientes.length ? pendientes : archivos.filter(item => item.preview)
  const ocupado = archivos.some(item => item.activo)

  function agregar(files) {
    const nuevos = Array.from(files, file => {
      const error = file.size > 10_000_000 ? "Supera los 10 MB" :
        !["image/jpeg", "image/png", "image/webp"].includes(file.type) ? "Formato no admitido" : null
      return {
        file, key: crypto.randomUUID(), error,
        estado: error ? "Error" : "Preparada",
        preview: error ? null : URL.createObjectURL(file),
      }
    })
    cambiarArchivos(lista => [...lista, ...nuevos])
  }

  function quitar(item) {
    // Devolvemos al navegador la memoria de la vista previa y del resultado.
    if (item.preview) URL.revokeObjectURL(item.preview)
    if (item.url) URL.revokeObjectURL(item.url)
    cambiarArchivos(lista => lista.filter(actual => actual.key !== item.key))
  }

  function enviar(event) {
    event.preventDefault()
    if (ocupado || !lote.length) return
    const opciones = new FormData(event.currentTarget)
    for (const item of lote) {
      // La clave local permite actualizar solo la fila que acaba de responder.
      const actualizar = cambios => cambiarArchivos(lista => lista.map(actual =>
        actual.key === item.key ? { ...actual, ...cambios } : actual
      ))
      if (item.url) URL.revokeObjectURL(item.url)
      actualizar({ activo: true, estado: "Subiendo", url: null, error: null, id: null })
      procesar(item.file, opciones, actualizar)
        .then(resultado => actualizar({ ...resultado, activo: false }))
        .catch(error => {
          const mensaje = error.name === "TimeoutError"
            ? "Tiempo de espera agotado. El servidor podría seguir procesando."
            : error.message
          actualizar({ estado: "Error", error: mensaje, activo: false })
        })
    }
  }

  return <>
    <header><div className="barra">
      <strong><Layers /> QueueFoundry</strong><small>Procesamiento local</small>
    </div></header>
    <main>
      <h1>Procesar imágenes</h1>
      <p>Convierte, redimensiona y comprime tus archivos en un solo paso.</p>
      <div className="paneles">
        <section>
          <h2><Images /> Imágenes <span className="contador">{archivos.length}</span></h2>
          <label className={arrastrando ? "zona activa" : "zona"}
            onDragOver={e => { e.preventDefault(); resaltar(true) }}
            onDragLeave={() => resaltar(false)}
            onDrop={e => { e.preventDefault(); resaltar(false); agregar(e.dataTransfer.files) }}>
            <input type="file" multiple accept="image/jpeg,image/png,image/webp"
              aria-label="Seleccionar imágenes"
              onChange={e => { agregar(e.target.files); e.target.value = "" }} />
            <span className="icono"><Images /></span>
            <b>Arrastra tus imágenes aquí</b>
            <small>JPG, PNG o WebP · Hasta 10 MB y 25 MP por imagen</small>
            <span className="elegir"><Plus /> Seleccionar imágenes</span>
          </label>
          <div aria-live="polite">
            {archivos.map(item => <article key={item.key}>
              {item.preview && <img src={item.preview} alt="" />}
              <div>
                <b>{item.file.name}</b>
                <small className={item.error ? "error" : ""}>
                  {item.url ? "Original" : item.error || item.estado} · {tamano(item.file.size)}
                </small>
              </div>
              {item.id && !item.url && (
                <a href={"/jobs/" + item.id} target="_blank" rel="noreferrer">Consultar</a>
              )}
              {item.activo && <LoaderCircle className="giro" />}
              {!item.activo && <button aria-label={"Quitar " + item.file.name}
                onClick={() => quitar(item)}><X /></button>}
              {item.url && (
                <div className="resultado">
                  <img src={item.url} alt="" />
                  <div>
                    <b>{item.nombre}</b>
                    <small>Resultado · {tamano(item.bytes)}</small>
                  </div>
                  <a href={item.url} download={item.nombre} aria-label={"Descargar " + item.nombre}>
                    <Download /> Descargar
                  </a>
                </div>
              )}
            </article>)}
          </div>
        </section>
        <form onSubmit={enviar}>
          <Ajustes />
          <button className="enviar" disabled={ocupado || !lote.length}>
            {ocupado ? "Procesando…" : !pendientes.length && lote.length
              ? "Volver a procesar"
              : pendientes.length === 1 ? "Procesar imagen" : "Procesar imágenes"}
            <ArrowRight />
          </button>
          <small role="status">
            {ocupado ? "Esperando el resultado del servidor…" :
              archivos.some(item => item.url) ? "Pulsa Descargar junto a cada imagen lista." :
              !lote.length ? "Selecciona una imagen válida para empezar." : ""}
          </small>
        </form>
      </div>
    </main>
  </>
}

createRoot(document.getElementById("root")).render(<App />)
