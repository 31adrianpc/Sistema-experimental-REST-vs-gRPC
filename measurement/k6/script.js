// Script de carga de k6 (tarea 4.1.9).
//
// Modelo cerrado: VUS usuarios virtuales que, durante DURATION_S segundos, repiten sin pausa
// enviar una solicitud al orquestador, esperar su respuesta y volver a enviar. La concurrencia
// es VUS. Es el mismo script para las dos versiones: la interfaz externa es HTTP/REST en ambas.
//
// Lo lanza measurement/k6/run.sh, que le pasa VUS y DURATION_S con -e; el id de corrida solo
// lo usa run.sh, para nombrar los archivos de salida. Sin umbrales ni condiciones de aborto: la
// corrida dura siempre lo pedido, y lo que haya pasado se juzga después, sobre los archivos.
//
// Las decisiones y sus motivos están en la entrada 35 de docs/decisiones-pendientes.md.

import http from 'k6/http';
import exec from 'k6/execution';

// Por la red del despliegue y el nombre del servicio, sin puertos publicados (entrada 13).
const URL = 'http://orchestrator-service:8080/api/products/summary';

// Identificadores de 1 a PRODUCT_IDS, muy por debajo de 2^53 (entrada 24).
const PRODUCT_IDS = 1000;

function positiveInteger(name) {
  const raw = __ENV[name];
  if (raw === undefined || !/^[1-9][0-9]*$/.test(raw)) {
    throw new Error(`${name} debe ser un entero positivo: ${raw}`);
  }
  return parseInt(raw, 10);
}

const VUS = positiveInteger('VUS');
const DURATION_S = positiveInteger('DURATION_S');

export const options = {
  // Bajo carga solo se registra el código de estado: el cuerpo se lee entero, porque
  // http_req_duration termina al recibirlo, pero se descarta sin analizarlo (anexo H, H.1).
  discardResponseBodies: true,
  // Las únicas etiquetas que se escriben en la salida en bruto: status, de la que sale
  // estado_http, y error_code, que dice por qué una solicitud no tuvo respuesta (status 0).
  systemTags: ['status', 'error_code'],
  scenarios: {
    load: {
      executor: 'constant-vus',
      vus: VUS,
      duration: `${DURATION_S}s`,
      // Por encima del plazo de 30 s de cada solicitud: al terminar la duración, toda solicitud
      // en curso acaba, con respuesta o con plazo vencido, y queda registrada antes del corte
      // forzoso. Con el valor por defecto, también 30 s, empataría con el plazo.
      gracefulStop: '35s',
    },
  },
};

const PARAMS = {
  headers: { 'Content-Type': 'application/json' },
  // Por encima de los 10 s del orquestador: k6 nunca corta una solicitud que el sistema iba a
  // completar.
  timeout: '30s',
};

export default function () {
  // Secuencia determinista, la misma en las dos versiones: el usuario virtual v (desde 1), en
  // su iteración i (desde 0), envía ((i · VUS + v − 1) mod 1000) + 1. En cada ronda, los VUS
  // usuarios cubren identificadores consecutivos, y la secuencia recorre de 1 a 1000 y vuelve
  // a empezar. Regla provisional (entrada 24).
  const productId =
    ((exec.vu.iterationInScenario * VUS + exec.vu.idInTest - 1) % PRODUCT_IDS) + 1;
  // Cada usuario virtual reutiliza su conexión, como hace k6 por defecto. Sin check(): el
  // código de estado ya queda en la salida en bruto, y un check escribiría una fila más por
  // solicitud.
  http.post(URL, JSON.stringify({ productId }), PARAMS);
}
