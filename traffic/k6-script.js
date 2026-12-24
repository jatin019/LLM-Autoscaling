import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  stages: [
    { duration: '20s', target: 10 },
    { duration: '20s', target: 50 },
    { duration: '10s', target: 120 },
    { duration: '20s', target: 0 },
  ],
};

export default function () {
  const q = Math.random().toString(36).slice(2);
  const url = __ENV.API_URL + `/infer?query=${q}`;
  http.get(url);
  sleep(0.1);
}
