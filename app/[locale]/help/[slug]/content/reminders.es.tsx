import type HelpScreenshot from '@/components/HelpScreenshot';

export default function RemindersContent({ Screenshot }: { Screenshot: typeof HelpScreenshot }) {
  return (
    <>
      <section className="help-section">
        <h2 className="help-section-title">¿Qué son los recordatorios de revisión?</h2>
        <p>
          Los recordatorios de revisión te notifican cuando una colmena lleva demasiado tiempo
          sin una visita según el intervalo que hayas elegido. Las revisiones regulares son la
          base de un buen manejo de varroa — los recordatorios te ayudan a mantener el ritmo
          incluso en semanas ocupadas.
        </p>
        <div className="help-callout info">
          <i className="fas fa-info-circle" />
          <p><strong>Permite las notificaciones.</strong> La app lo pregunta una vez después de iniciar sesión. Si dijiste que no, actívalas en los ajustes del teléfono, en Aplicaciones → HivePulse → Notificaciones.</p>
        </div>
        <Screenshot src="/docs/screenshots/android-settings-reminders.png" caption="Sección de recordatorios de revisión en Ajustes con el interruptor y el selector de intervalo" />
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Configurar recordatorios</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Abrir Ajustes</strong>
              <p>Toca la pestaña Ajustes en la navegación inferior de iOS o Android.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Desplázate hasta Recordatorios de revisión</strong>
              <p>Activa el interruptor para habilitar los recordatorios.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Establece el intervalo de recordatorio</strong>
              <p>Elige cuántos días después de la última revisión quieres recibir un recordatorio. Una elección habitual es 7 días durante la temporada activa.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">4</span>
            <div className="help-step-body">
              <strong>Establece la ventana de temporada</strong>
              <p>Elige los meses en los que los recordatorios deben estar activos (p. ej. abril–septiembre en climas templados). Fuera de esta ventana no se envían recordatorios — no es necesario inspeccionar una colonia invernada cada semana. Activa «Recordarme todo el año» para recibirlos todos los meses. Si no, el primer y el último mes están incluidos; se puede elegir un solo mes o una temporada que pase al año siguiente. La línea de abajo resume tu elección.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">5</span>
            <div className="help-step-body">
              <strong>Toca Guardar ajustes de recordatorio</strong>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Ajustes de recordatorio explicados</h2>
        <div className="help-stat-grid">
          <div className="help-stat-card">
            <div className="help-stat-card-name">Intervalo de recordatorio</div>
            <div className="help-stat-card-desc">
              Número de días después de la revisión más reciente antes de que se active un recordatorio.
              Opciones habituales: 7 días (semanal) para el manejo activo de varroa, 14 días para
              apicultores de mano ligera, 21–28 días para apicultores naturales.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Desde</div>
            <div className="help-stat-card-desc">
              El primer mes de la temporada activa de revisión. Los recordatorios no se activarán antes de este mes.
              En Europa del Norte suele ser abril o mayo.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Hasta</div>
            <div className="help-stat-card-desc">
              El último mes de la temporada activa. Después de este mes los recordatorios se silencian
              hasta el inicio de la siguiente temporada. En Europa del Norte suele ser agosto o septiembre.
            </div>
          </div>
        </div>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Push o correo, o ambos</h2>
        <p>
          Un recordatorio puede llegarte de dos formas, que se activan por separado en tu perfil:
        </p>
        <ul style={{ paddingLeft: 20, color: 'var(--text-secondary)', lineHeight: 1.8, fontSize: '.9rem' }}>
          <li><strong>Notificación push</strong> — en las apps de iPhone y Android, en el dispositivo donde permitiste las notificaciones.</li>
          <li><strong>Correo electrónico</strong> — a la dirección de tu cuenta, la única opción si trabajas solo desde el navegador.</li>
        </ul>
        <p>
          Ambos usan el mismo intervalo y la misma temporada, así que activar el correo no duplica los avisos:
          solo añade un segundo canal para el mismo recordatorio.
        </p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Consejos</h2>
        <div className="help-callout tip">
          <i className="fas fa-lightbulb" />
          <p>Ajusta la ventana de temporada según tu clima local — no es necesario que te recuerden inspeccionar una colonia en invierno.</p>
        </div>
        <div className="help-callout tip">
          <i className="fas fa-lightbulb" />
          <p>Durante la ventana crítica de tratamiento pre-invernal de varroa (generalmente agosto–septiembre), considera reducir temporalmente tu intervalo a 7 días para mantenerte al día con los recuentos de ácaros.</p>
        </div>
      </section>
    </>
  );
}
