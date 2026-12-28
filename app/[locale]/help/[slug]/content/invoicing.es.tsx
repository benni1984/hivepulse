import type HelpScreenshot from '@/components/HelpScreenshot';

export default function InvoicingContentEs({ Screenshot }: { Screenshot: typeof HelpScreenshot }) {
  void Screenshot;
  return (
    <>
      <section className="help-section">
        <h2 className="help-section-title">Qué es el área de facturas</h2>
        <p>En <strong>Panel → Facturas</strong> escribes facturas y abonos franceses para la tienda, el mercado, el restaurante o la cooperativa a la que vendes, y los descargas como <strong>Factur-X</strong>: un PDF legible que lleva dentro la factura electrónica (XML EN 16931). El PDF siempre está en francés.</p>
        <p>Existe solo en la web, a propósito: una factura se hace en el escritorio, no delante de la colmena. Las apps no tienen pantalla de facturación. Por ahora vale solo para Francia y no es asesoramiento fiscal ni jurídico.</p>
        <p><strong>HivePulse crea el archivo, no lo envía.</strong> No es una plataforma homologada de facturación electrónica. Subes el PDF a tu propia plataforma o se lo das a tu gestor. La entrada <strong>Factura electrónica</strong> del menú explica qué cambia en Francia y en qué fijarte en una plataforma.</p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Configurar una vez</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Rellenar la pestaña Empresa</strong>
              <p>El nombre, la dirección y el SIRET son obligatorios antes de la primera factura; el número de IVA, los datos bancarios, un logo y los colores son opcionales. Si no cobras IVA (franchise en base de TVA), marca la casilla y todos los precios se toman tal cual. Aquí eliges también la numeración: prefijo, empezar cada año o correlativa, número de cifras y, si ya has emitido facturas en otro sitio, el primer número. En cuanto hay una factura del año, el formato se mantiene hasta el año siguiente. Cambiar estos datos después nunca modifica las facturas ya hechas.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Añadir clientes</strong>
              <p>En <strong>Clientes</strong> guardas las tiendas y cooperativas a las que facturas a menudo. También puedes escribir un cliente directamente en la factura y marcar la casilla para guardarlo.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Añadir productos</strong>
              <p>En <strong>Productos</strong> guardas lo que vendes, por ejemplo miel por tamaño de tarro, cera, enjambres o polinización, con unidad, tipo de IVA y precio. Escribe el precio sin o con IVA, el otro se calcula.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Escribir una factura</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Pulsar Nueva factura</strong>
              <p>Elige un cliente guardado o pulsa <strong>Nuevo cliente</strong> para escribirlo, y pon las fechas. La fecha de entrega es por defecto la de la factura y el vencimiento sigue tu plazo de pago.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Añadir las líneas</strong>
              <p>Tus productos guardados aparecen en una lista: pon la cantidad en cada uno que vendas. Para lo demás, pulsa <strong>Registrar un producto nuevo</strong> y escribe la línea con cantidad, unidad, tipo de IVA y precio. El IVA se calcula por tipo sobre la suma de las líneas, para que los totales no se desvíen por un céntimo. El tipo lo escribes tú; debe estar admitido por las reglas francesas de factura electrónica. Una línea al 0 % necesita el motivo de la exención. Los números siguen las fechas: una factura no puede tener fecha anterior a la última ni futura.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Revisar la vista previa y crear</strong>
              <p>La vista previa muestra tus datos y se actualiza mientras escribes. Al crearla, la factura recibe el siguiente número del año, por ejemplo FA-2026-0001.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">4</span>
            <div className="help-step-body">
              <strong>Descargarla</strong>
              <p>Abre la factura y descarga el PDF (Factur-X) o el XML solo.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Corregir un error</h2>
        <p>Una factura emitida <strong>nunca se modifica ni se borra</strong>, y hay una sola numeración para facturas y abonos juntos. Un error se corrige con un abono (avoir), numerado AV-… .</p>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Abrir la factura</strong>
              <p>En la página de la factura, en Abono, indica el motivo (motif).</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Elegir qué se devuelve</strong>
              <p>Selecciona las líneas y las cantidades. Un abono nunca puede devolver más de lo que queda de la factura.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Crear el abono</strong>
              <p>Después emite, si hace falta, una factura nueva y correcta.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Guardar una copia</h2>
        <p>HivePulse no es un archivo certificado, y el plazo legal de conservación (en Francia, normalmente diez años) es cosa tuya. Al final de la pestaña Facturas descargas <strong>todo en un ZIP</strong>: cada factura y cada abono como PDF Factur-X y como XML, más un archivo que permite restaurarlo todo, también en otra cuenta. La importación solo añade lo que falta.</p>
        <p>Si borras tu cuenta, las facturas se borran con ella; la app te pide antes una copia de seguridad.</p>
      </section>
    </>
  );
}
