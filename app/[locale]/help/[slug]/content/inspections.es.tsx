import type HelpScreenshot from '@/components/HelpScreenshot';

export default function InspectionsContent({ Screenshot }: { Screenshot: typeof HelpScreenshot }) {
  return (
    <>
      <section className="help-section">
        <h2 className="help-section-title">¿Qué es una revisión?</h2>
        <p>
          Una revisión es una única visita a una colmena. Cada vez que abre una colmena, registra
          lo que observa como un registro de inspección: indicadores de salud, datos de población, estado de la reina,
          y cualquier tratamiento o alimentación que haya aplicado. Con el tiempo, estos registros construyen un cuadro de
          la salud de la colonia que los gráficos y análisis de tendencias pueden revelar.
        </p>
        <Screenshot src="/docs/screenshots/android-inspection-form.png" caption="Formulario de revisión abierto en una colmena, mostrando todas las secciones" />
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Registrar una revisión</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Abrir la colmena</strong>
              <p>Navegue a la pantalla de detalles de la colmena — a través de la lista de colmenares o escaneando el código QR en la caja.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Tocar Nueva revisión</strong>
              <p>El formulario de revisión se abre. La fecha es por defecto hoy pero puede cambiarse (para registrar visitas pasadas).</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Rellenar lo que observa</strong>
              <p>Solo la fecha es obligatoria. Todos los demás campos son opcionales — registre lo que revisó y omita el resto.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">4</span>
            <div className="help-step-body">
              <strong>Guardar</strong>
              <p>La revisión se agrega al historial de la colmena y contribuye inmediatamente a los gráficos de tendencias.</p>
            </div>
          </li>
        </ol>
        <Screenshot src="/docs/screenshots/android-inspection-form-bottom.png" caption="El final de la revisión — peso, notas y el botón Guardar" />
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Mirar atrás mientras registras</h2>
        <p>
          Las dos apps (iPhone y Android) te muestran la colmena antes de empezar. Debajo de los datos de la colmena está la tarjeta <strong>Última revisión</strong>: la fecha, si viste a la reina y las notas que escribiste. Tócala para leer la revisión completa.
        </p>
        <p>
          Al empezar una revisión nueva, el formulario tiene dos páginas: <strong>Esta revisión</strong> y <strong>Revisiones anteriores</strong>. Desliza hacia un lado, o toca el nombre arriba, para cambiar. Las revisiones anteriores muestran las notas y lo que registraste, para comparar con la colmena abierta. Vuelve deslizando para seguir donde estabas.
        </p>
        <p>
          El sitio web muestra el mismo historial en la lista de revisiones de la colmena.
        </p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Sin conexión</h2>
        <p>
          Las dos aplicaciones (iPhone y Android) registran revisiones sin cobertura. La revisión se guarda primero en el teléfono y aparece en la lista como <strong>Pendiente de subir</strong>; se envía en cuanto haya conexión. No se pierde nada si te quedas sin cobertura en plena revisión. Si el servidor no acepta una de estas revisiones, por ejemplo porque el colmenar ya no se comparte contigo, la lista de colmenares lo indica: puedes mirarla, enviarla de nuevo o descartarla. Las revisiones que ya tienes también se pueden cambiar y borrar sin cobertura. Si otra persona cambió la misma revisión entretanto, los campos distintos se combinan y se conservan los dos textos de las notas; si ambos cambiasteis el mismo campo, la lista de colmenares lo indica y tú decides qué valor vale. Una revisión que aún está pendiente de subir también se puede abrir, cambiar y borrar.
        </p>
        <p>
          Las dos aplicaciones muestran también sin cobertura lo que ya tienen: colmenares, colmenas, revisiones, tratamientos previstos, historial de traslados, campos propios, la pantalla de inicio y las colmenas que escaneas. La copia del teléfono se actualiza cada vez que hay conexión; la línea sobre la lista de colmenares indica de cuándo es. Planificar o marcar tratamientos, trasladar colmenas y editar colmenares y colmenas siguen necesitando conexión, igual que las estadísticas y el año apícola. Si tu sesión caduca, las apps siguen abiertas: puedes consultar y anotar, y la lista de colmenares te ofrece iniciar sesión de nuevo. Entonces se sube lo que anotaste.
        </p>
        <p>
          La web necesita conexión.
        </p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Todos los campos de revisión explicados</h2>

        <h3 style={{ fontSize: '.95rem', fontWeight: 700, marginBottom: 12, color: 'var(--text-primary)' }}>Salud de la colonia</h3>
        <div className="help-stat-grid">
          <div className="help-stat-card">
            <div className="help-stat-card-name">Infestación de varroa</div>
            <div className="help-stat-card-desc">
              Cuánto está infestada la colonia por ácaros Varroa destructor, elegido entre Ninguna, Baja, Media o Alta. Evalúela con un lavado de muestra (azúcar glas o alcohol con ~100 abejas) o una bandeja. Es el indicador de salud más importante: una carga alta de ácaros acorta la vida de las obreras, debilita la colonia y transmite virus.
            </div>
            <span className="help-stat-card-good">Bien: Ninguna o Baja (0–2 ácaros por 100)</span>{' '}
            <span className="help-stat-card-warn">Actuar: Media o Alta (3+ ácaros por 100)</span>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Comportamiento de la colonia</div>
            <div className="help-stat-card-desc">
              Cómo se comportaron las abejas durante la revisión.
              <br /><strong>Tranquila</strong> — las abejas eran dóciles, se movían despacio, pocas picaduras.<br />
              <strong>Nerviosa</strong> — las abejas estaban agitadas, difíciles de manejar.<br />
              <strong>Agresiva</strong> — las abejas atacaban activamente, múltiples picaduras.
            </div>
            <span className="help-stat-card-good">Objetivo: principalmente Tranquila</span>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Reina vista</div>
            <div className="help-stat-card-desc">
              Marque esto si confirmó visualmente la reina durante la revisión.
              Si ve huevos frescos pero no la reina misma, déjelo sin marcar — los huevos son solo evidencia indirecta.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Color de la reina</div>
            <div className="help-stat-card-desc">
              La codificación de color internacional SICAMM por año. Blanco (años terminados en 1/6), Amarillo (2/7),
              Rojo (3/8), Verde (4/9), Azul (5/0). Le ayuda a rastrear la edad de la reina.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Celdas de enjambre vistas</div>
            <div className="help-stat-card-desc">
              Marque esto si detectó celdas reales que se están construyendo para el enjambre. Esta es una advertencia temprana
              de que la colonia puede enjambrar en cuestión de días.
            </div>
            <span className="help-stat-card-warn">Acción requerida si está marcado</span>
          </div>
        </div>

        <h3 style={{ fontSize: '.95rem', fontWeight: 700, margin: '24px 0 12px', color: 'var(--text-primary)' }}>Población</h3>
        <div className="help-stat-grid">
          <div className="help-stat-card">
            <div className="help-stat-card-name">Marcos de cría</div>
            <div className="help-stat-card-desc">
              Número de marcos que contienen cría (huevos, larvas o celdas operculadas). Esto mide el potencial de crecimiento de la colonia.
              Una colonia fuerte y saludable en la temporada alta generalmente llena 7–9 marcos en una Langstroth estándar.
            </div>
            <div className="help-stat-card-desc">En las apps eliges el número tocándolo directamente: del 0 al 10 como botones grandes, pensados para manos con guantes. Al tocar de nuevo el número elegido, se borra.</div>
            <span className="help-stat-card-good">Bueno (primavera/verano): 6–9 marcos</span>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Marcos de miel</div>
            <div className="help-stat-card-desc">
              Número de marcos que contienen miel almacenada. Importante para monitorear las reservas de invierno.
              Una colonia necesita aproximadamente 15–20 kg de miel para sobrevivir un invierno frío.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Fuerza de la población</div>
            <div className="help-stat-card-desc">
              Su impresión general de la fuerza de la colonia: Débil, Media o Fuerte. Útil cuando desea rastrear la población relativa sin contar marcos individuales.
            </div>
          </div>
        </div>

        <h3 style={{ fontSize: '.95rem', fontWeight: 700, margin: '24px 0 12px', color: 'var(--text-primary)' }}>Peso &amp; tratamiento</h3>
        <div className="help-stat-grid">
          <div className="help-stat-card">
            <div className="help-stat-card-name">Peso (kg)</div>
            <div className="help-stat-card-desc">
              Peso total de la colmena desde una balanza. Rastrear el peso a lo largo del tiempo muestra los flujos de néctar y
              el consumo de reservas de invierno sin abrir la colmena.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Tratamiento aplicado</div>
            <div className="help-stat-card-desc">
              Campo de texto libre para registrar cualquier tratamiento de varroa, antibiótico u otro medicamento utilizado.
              Mantener registros de tratamiento es un requisito legal en muchos países.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Alimentación realizada</div>
            <div className="help-stat-card-desc">
              Casilla para registrar que alimentó a la colonia. Use el campo Notas para especificar el tipo y cantidad.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Tipo de alimentación</div>
            <div className="help-stat-card-desc">
              Lo que alimentó: jarabe de azúcar, candi, sustituto de polen, etc.
            </div>
          </div>
        </div>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Consejos</h2>
        <div className="help-callout tip">
          <i className="fas fa-lightbulb" />
          <p>Evalúe la infestación de varroa siempre de la misma forma (mismo método de muestreo, mismos umbrales) para que el gráfico de tendencias sea comparable entre revisiones.</p>
        </div>
        <div className="help-callout tip">
          <i className="fas fa-lightbulb" />
          <p>Incluso una revisión parcial (solo comportamiento y cuadros de cría) es valiosa. Los registros parciales consistentes son mejores que los registros perfectos que ocurren una vez al año.</p>
        </div>
      </section>
    </>
  );
}
