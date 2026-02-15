/**
 * POST JSON and parse the response, raising on non-OK status.
 * @param {string} path
 * @param {object} payload
 * @param {string|null} token
 * @returns {Promise<object>}
 */
export const postJson = async (path, payload, token) => {
  const headers = { "Content-Type": "application/json" };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(path, {
    method: "POST",
    headers,
    body: JSON.stringify(payload),
  });

  const text = await response.text();
  let data = {};
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      throw new Error("Received an invalid response from the server.");
    }
  }

  if (!response.ok) {
    throw new Error(data.detail || "Request failed.");
  }

  return data;
};

/**
 * GET JSON and parse the response, raising on non-OK status.
 * @param {string} path
 * @param {string|null} token
 * @returns {Promise<object>}
 */
export const getJson = async (path, token) => {
  const headers = {};
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(path, {
    method: "GET",
    headers,
  });

  const text = await response.text();
  let data = {};
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      throw new Error("Received an invalid response from the server.");
    }
  }

  if (!response.ok) {
    throw new Error(data.detail || "Request failed.");
  }

  return data;
};
