import ws from 'k6/ws';
import { check, sleep } from 'k6';
import { Counter, Trend } from 'k6/metrics';

// Метрики
const msgSent = new Counter('msg_sent');    
const msgEchoed = new Counter('msg_echoed');
const msgLatency = new Trend('msg_latency');
const wsErrors = new Counter('ws_errors');


const USERS = Number(__ENV.USERS || 100);
const WRITE_DURATION = 60;

export const options = {
  vus: USERS,
  duration: '2m',
  thresholds: {
    'msg_latency': ['p(95)<500'],
    'ws_errors':   ['count<1000'],
  },
};

export default function () {
  const username = `user_${__VU}`;
  const url = `ws://localhost:8000/ws/${username}`;

  const res = ws.connect(url, {}, function (socket) {
    socket.on('open', () => {
      console.log(`connected: ${username}`);
    });

    socket.on('message', () => {
      msgEchoed.add(1);
    });

    socket.on('error', (e) => {
      wsErrors.add(1);
      console.error(`error: ${e}`);
    });

    socket.on('close', () => {
      console.log(`disconnected: ${username}`);
    });

    const endTime = Date.now() + WRITE_DURATION * 1000;
    let i = 0;
    while (Date.now() < endTime) {
      const start = Date.now();
      socket.send(JSON.stringify({
        type: 'message',
        text: `msg ${i} from ${username}`,
      }));
      msgSent.add(1);
      msgLatency.add(Date.now() - start);
      i++;
      sleep(0.5);
    }

    socket.close();
  });

  check(res, { 'status is 101': (r) => r && r.status === 101 });
}