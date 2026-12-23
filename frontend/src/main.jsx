import React, { useEffect, useState } from "react"
import { createRoot } from "react-dom/client"
import { ArrowRight, ArrowRightLeft, Download, Images, Minimize2, Scaling, RotateCw, LoaderCircle, Plus, Settings, SlidersHorizontal, X } from "lucide-react"
import { procesar } from "./jobs"
import { traducir } from "./idiomas"
import logo from "./LogoQF.png"
import "./style.css"

// El icono de la pestaña usa el mismo color de tema que la cabecera.
const marca = new Image()
marca.onload = () => {
  const canvas = document.createElement("canvas")
  canvas.width = canvas.height = 64
  const ctx = canvas.getContext("2d")
  ctx.drawImage(marca, 0, 0, 64, 64)
  ctx.globalCompositeOperation = "source-in"
  ctx.fillStyle = getComputedStyle(document.body).getPropertyValue("--accent").trim()
  ctx.fillRect(0, 0, 64, 64)
  const icono = document.createElement("link")
  icono.rel = "icon"
  icono.href = canvas.toDataURL()
  document.head.append(icono)
}
marca.src = logo

const categorias = {
  Imágenes: ["JPEG", "PNG", "WEBP", "AVIF", "BMP", "TIFF", "GIF"],
  Documentos: ["PDF", "DOCX"],
}
const niveles = { JPEG: 85, PNG: 6, WEBP: 80, AVIF: 75 }
const herramientas = {
  convertir: { nombre: "Convertir", icono: ArrowRightLeft, titulo: "Convertir archivos",
    descripcion: "Cambia el formato de tus imágenes o convierte documentos entre PDF y Word." },
  comprimir: { nombre: "Comprimir", icono: Minimize2, titulo: "Comprimir imágenes",
    descripcion: "Elige un formato de salida y ajusta la calidad o el nivel de compresión." },
  redimensionar: { nombre: "Redimensionar", icono: Scaling, titulo: "Redimensionar imágenes",
    descripcion: "Define el ancho y el alto en píxeles. Deja una dimensión vacía para calcularla automáticamente." },
  girar: { nombre: "Girar y voltear", icono: RotateCw, titulo: "Girar y voltear imágenes",
    descripcion: "Gira la imagen en sentido horario o inviértela en horizontal o vertical." },
}
const extensiones = [".jpg", ".jpeg", ".png", ".webp", ".avif", ".bmp", ".tif", ".tiff", ".gif", ".pdf", ".docx"]
function Preferencias({ idioma, cambiarIdioma, t }) {
  return <>
    <button className="preferencias" type="button" popoverTarget="preferencias"
      aria-label={t("Ajustes")} title={t("Ajustes")}>
      <Settings aria-hidden="true" />
    </button>
    <div id="preferencias" popover="auto">
      <label>{t("Idioma")}
        <select value={idioma} onChange={event => cambiarIdioma(event.target.value)}>
          <option value="es" lang="es">Español</option>
          <option value="en" lang="en">English</option>
        </select>
      </label>
    </div>
  </>
}

function Ajustes({ lote, herramienta, t }) {
  const convertir = herramienta === "convertir"
  const comprimir = herramienta === "comprimir"
  const grupos = comprimir ? { Imágenes: Object.keys(niveles) } : categorias
  const [seleccion, cambiarFormato] = useState(comprimir ? "WEBP" : "")
  const imagenes = !lote.length || lote.some(item => !item.salidaDocumento)
  const compatible = tipo => {
    if (!lote.length) return true
    if (categorias.Imágenes.includes(tipo)) return imagenes
    return lote.every(item => item.salidaDocumento === tipo)
  }
  const formato = compatible(seleccion) ? seleccion : ""
  const conviertePdfADocx = convertir && (formato === "DOCX" || lote.some(item => item.salidaDocumento === "DOCX"))
  const usaFormatoDeImagen = categorias.Imágenes.includes(formato) || lote.some(item => !item.salidaDocumento)
  const [proporcion, conservar] = useState(true)
  const png = formato === "PNG"
  const [nivel, ajustar] = useState(niveles[seleccion] ?? 0)

  return <>
    {(convertir || comprimir) && <label>{t("Formato")}
      <select name="output_format" value={formato} onChange={event => {
        cambiarFormato(event.target.value)
        ajustar(niveles[event.target.value] ?? 0)
      }}>
        {convertir && <option value="">{t("Automático")}</option>}
        {Object.entries(grupos).map(([nombre, formatos]) => (
          <optgroup key={nombre} label={t(nombre)}>
            {formatos.map(tipo => (
              <option key={tipo} value={tipo} disabled={!compatible(tipo)}>
                {tipo === "WEBP" ? "WebP" : tipo}
              </option>
            ))}
          </optgroup>
        ))}
      </select>
    </label>}
    {imagenes && !categorias.Documentos.includes(formato) && <>
      {formato in niveles && <>
        <label>{png ? t("Compresión") : t("Calidad")} <output>{nivel}</output>
          <input type="range" name={png ? "compress_level" : "quality"}
            min={png ? 0 : 1} max={png ? 9 : formato === "JPEG" ? 95 : 100}
            value={nivel} onChange={event => ajustar(Number(event.target.value))} />
        </label>
      </>}
      {herramienta === "girar" && <div className="dimensiones">
        <label>{t("Giro horario")}
          <select name="rotation">
            <option value="">{t("Sin giro")}</option>
            {[90, 180, 270].map(n => <option key={n} value={n}>{n}°</option>)}
          </select>
        </label>
        <label>{t("Volteo")}
          <select name="flip">
            <option value="">{t("Ninguno")}</option>
            <option value="horizontal">Horizontal</option>
            <option value="vertical">Vertical</option>
          </select>
        </label>
      </div>}
      {herramienta === "redimensionar" && <>
        <div className="dimensiones">
          <label>{t("Ancho (px)")}<input type="number" min="1" max="10000" name="width" placeholder="Auto" /></label>
          <label>{t("Alto (px)")}<input type="number" min="1" max="10000" name="height" placeholder="Auto" /></label>
        </div>
        <label className="check">
          <input type="checkbox" checked={proporcion} onChange={e => conservar(e.target.checked)} />
          {t("Mantener proporciones")}
        </label>
        <input type="hidden" name="keep_aspect_ratio" value={String(proporcion)} />
      </>}
      {usaFormatoDeImagen && <small>
        {convertir && !formato && t("En automático se conserva el formato de imagen.") + " "}
        {t("Solo imágenes estáticas de hasta 25 MP. Se eliminan los datos EXIF.")}
      </small>}
    </>}
    {conviertePdfADocx && <small>
      {t("PDF → DOCX admite hasta 50 páginas con texto, sin OCR. El diseño puede variar.")}
    </small>}
  </>
}

function App() {
  const [idioma, cambiarIdioma] = useState(() => {
    try {
      return localStorage.getItem("queuefoundry.idioma") === "es" ? "es" : "en"
    } catch {
      return "en"
    }
  })
  const t = texto => traducir(idioma, texto)
  const tamano = bytes => (bytes / 1_000_000).toLocaleString(idioma, { maximumFractionDigits: 3 }) + " MB"

  useEffect(() => {
    document.documentElement.lang = idioma
    document.title = "QueueFoundry · " + traducir(idioma, "Procesador de archivos")
    try {
      localStorage.setItem("queuefoundry.idioma", idioma)
    } catch {
      // Si el navegador bloquea el almacenamiento, el idioma sigue activo en esta página.
    }
  }, [idioma])

  const [herramienta, elegir] = useState("convertir")
  const actual = herramientas[herramienta]
  const convertir = herramienta === "convertir"
  const admitidas = convertir ? extensiones : extensiones.filter(ext => ![".pdf", ".docx"].includes(ext))
  const [archivos, cambiarArchivos] = useState([])
  const [arrastrando, resaltar] = useState(false)
  const visibles = convertir ? archivos : archivos.filter(item => !item.salidaDocumento)
  const pendientes = visibles.filter(item => item.estado === "Preparada")
  // Si ya terminó el lote, permite volver a usar los originales con otros ajustes.
  const lote = pendientes.length ? pendientes : visibles.filter(item => item.valido)
  const ocupado = archivos.some(item => item.activo)

  function agregar(files) {
    const nuevos = Array.from(files, file => {
      const extension = file.name.slice(file.name.lastIndexOf(".")).toLowerCase()
      const salidaDocumento = { ".pdf": "DOCX", ".docx": "PDF" }[extension]
      const error = file.size > 10_000_000 ? "Supera los 10 MB" :
        !extensiones.includes(extension) ? "Formato no admitido" : null
      return {
        file, salidaDocumento, valido: !error, key: crypto.randomUUID(), error,
        estado: error ? "Error" : "Preparada",
        preview: error || salidaDocumento || extension.startsWith(".tif") ? null : URL.createObjectURL(file),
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
      procesar(item.file, item.salidaDocumento ? [["output_format", item.salidaDocumento]] : opciones, actualizar)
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
      <strong><span className="logo" aria-hidden="true" /> QueueFoundry</strong>
      <nav aria-label={t("Herramientas")}>
        {Object.entries(herramientas).map(([id, { nombre, icono: Icono }]) => (
          <button key={id} type="button" aria-pressed={id === herramienta}
            onClick={() => elegir(id)}>
            <Icono aria-hidden="true" />{t(nombre)}
          </button>
        ))}
      </nav>
      <Preferencias idioma={idioma} cambiarIdioma={cambiarIdioma} t={t} />
    </div></header>
    <main>
      <h1>{t(actual.titulo)}</h1>
      <p>{t(actual.descripcion)}</p>
      <div className="paneles">
        <section>
          <h2><Images /> {convertir ? t("Archivos") : t("Imágenes")} <span className="contador">{visibles.length}</span></h2>
          <label className={arrastrando ? "zona activa" : "zona"}
            onDragOver={e => { e.preventDefault(); resaltar(true) }}
            onDragLeave={() => resaltar(false)}
            onDrop={e => { e.preventDefault(); resaltar(false); agregar(e.dataTransfer.files) }}>
            <input type="file" multiple accept={admitidas.join(",")}
              aria-label={t("Seleccionar archivos")}
              onChange={e => { agregar(e.target.files); e.target.value = "" }} />
            <span className="icono"><Images /></span>
            <b>{t("Arrastra tus archivos aquí")}</b>
            <small>JPG, PNG, WebP, AVIF, BMP, TIFF, {t("GIF estático")}{convertir && ", " + t("PDF o DOCX")} · {t("Hasta 10 MB")}</small>
            <span className="elegir"><Plus /> {t("Seleccionar archivos")}</span>
          </label>
          <div aria-live="polite">
            {!convertir && visibles.length < archivos.length && (
              <small>{t("Los documentos están en")} <button className="ir-convertir" onClick={() => elegir("convertir")}>{t("Convertir")}</button>.</small>
            )}
            {visibles.map(item => <article key={item.key}>
              {item.preview && <img src={item.preview} alt="" />}
              <div>
                <b>{item.file.name}</b>
                <small className={item.error ? "error" : ""}>
                  {item.url ? "Original" : t(item.error || item.estado)} · {tamano(item.file.size)}
                </small>
              </div>
              {item.id && !item.url && (
                <a href={"/jobs/" + item.id} target="_blank" rel="noreferrer">{t("Consultar")}</a>
              )}
              {item.activo && <LoaderCircle className="giro" />}
              {!item.activo && <button aria-label={t("Quitar") + " " + item.file.name}
                onClick={() => quitar(item)}><X /></button>}
              {item.url && (
                <div className="resultado">
                  {item.miniatura && <img src={item.url} alt="" />}
                  <div>
                    <b>{item.nombre}</b>
                    <small>{t("Resultado")} · {tamano(item.bytes)}</small>
                  </div>
                  <a href={item.url} download={item.nombre} aria-label={t("Descargar") + " " + item.nombre}>
                    <Download /> {t("Descargar")}
                  </a>
                </div>
              )}
            </article>)}
          </div>
        </section>
        <form onSubmit={enviar}>
          <h2><SlidersHorizontal /> {t("Ajustes de salida")}</h2>
          {/* Solo la herramienta activa envía sus campos. Cada pestaña conserva sus ajustes. */}
          {Object.keys(herramientas).map(id => (
            <fieldset key={id} disabled={id !== herramienta} hidden={id !== herramienta}>
              <Ajustes lote={lote} herramienta={id} t={t} />
            </fieldset>
          ))}
          <button className="enviar" disabled={ocupado || !lote.length}>
            {ocupado ? t("Procesando…") : !pendientes.length && lote.length
              ? t("Volver a procesar")
              : t(actual.nombre)}
            <ArrowRight />
          </button>
          <small role="status">
            {ocupado ? t("Esperando el resultado del servidor…") :
              visibles.some(item => item.url) ? t("Pulsa Descargar junto a cada resultado.") :
              !lote.length ? t("Selecciona un archivo válido para empezar.") : ""}
          </small>
        </form>
      </div>
    </main>
  </>
}

createRoot(document.getElementById("root")).render(<App />)
