/* API 클라이언트: 모든 fetch는 이 파일에서만 호출한다. (docs/api-spec.md 기준) */
(function () {
  'use strict';

  /**
   * error.code로 분기할 수 있는 에러.
   * - NETWORK_ERROR: 서버에 닿지 않음 (연결 끊김, 서버 꺼짐, 게이트웨이 502/503/504)
   * - TIMEOUT: 제한 시간 안에 응답이 없음
   * - 그 밖: 서버가 돌려준 error.code (docs/api-spec.md)
   */
  class ApiError extends Error {
    constructor(code, message, status, details) {
      super(message);
      this.name = 'ApiError';
      this.code = code;
      this.status = status;
      this.details = details === undefined ? null : details;
    }
  }

  const TIMEOUT_MS = 10000;
  const GATEWAY_STATUS = [502, 503, 504];

  const networkError = () =>
    new ApiError('NETWORK_ERROR', '인터넷 연결을 확인해 주세요.', 0, null);
  const timeoutError = () =>
    new ApiError('TIMEOUT', '응답이 너무 늦어요. 잠시 후 다시 시도해 주세요.', 0, null);

  function buildQuery(query) {
    const params = new URLSearchParams();
    Object.entries(query || {}).forEach(([key, value]) => {
      if (value === null || value === undefined) return;
      if (Array.isArray(value)) value.forEach((v) => params.append(key, String(v)));
      else params.append(key, String(value));
    });
    const s = params.toString();
    return s ? '?' + s : '';
  }

  async function request(method, path, { query, body } = {}) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
    const init = { method, headers: { Accept: 'application/json' }, signal: controller.signal };
    if (body !== undefined) {
      init.headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(body);
    }
    try {
      let res;
      try {
        res = await fetch('/api' + path + buildQuery(query), init);
      } catch (e) {
        throw e.name === 'AbortError' ? timeoutError() : networkError();
      }
      if (res.status === 204) return null;

      let data = null;
      try {
        data = await res.json();
      } catch (e) {
        // 본문 읽기 중 시간 초과/연결 끊김. 성공 응답이 깨졌다면 연결 문제로 본다.
        if (e.name === 'AbortError') throw timeoutError();
        if (res.ok) throw networkError();
        data = null; // 에러 응답이 JSON이 아니면 아래에서 상태 코드로 판단
      }
      if (!res.ok) {
        const err = data && data.error;
        if (err) throw new ApiError(err.code, err.message, res.status, err.details);
        if (GATEWAY_STATUS.includes(res.status)) throw networkError(); // 프록시가 서버에 못 닿은 경우
        throw new ApiError('INTERNAL_ERROR', '잠시 문제가 생겼어요. 다시 시도해 주세요.', res.status, null);
      }
      return data;
    } finally {
      clearTimeout(timer);
    }
  }

  window.ApiError = ApiError;
  window.api = {
    getFilters: () => request('GET', '/meta/filters'),
    // params: { category: [], max_price, max_spicy_level, party_size }
    getFoods: (params) => request('GET', '/foods', { query: params }),
    recommend: (payload) => request('POST', '/recommendations', { body: payload }),
    getHistory: (limit = 20, offset = 0) => request('GET', '/history', { query: { limit, offset } }),
    createHistory: (foodId, partySize) =>
      request('POST', '/history', { body: { food_id: foodId, party_size: partySize } }),
    deleteHistory: (id) => request('DELETE', '/history/' + encodeURIComponent(id)),
    clearHistory: () => request('DELETE', '/history'),
  };
})();
