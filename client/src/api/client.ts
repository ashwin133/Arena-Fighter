import type { z } from "zod";

import {
  authResponseSchema,
  lobbyListResponseSchema,
  runResponseSchema,
  scoreHistoryResponseSchema,
} from "../protocol/schemas";
import type {
  AuthResponse,
  LobbyListResponse,
  RunResponse,
  ScoreHistoryResponse,
} from "../protocol/types";

interface RequestOptions {
  method?: "GET" | "POST";
  token?: string | null;
  body?: unknown;
}

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
    this.name = "ApiError";
  }
}

async function requestJson<T>(
  path: string,
  schema: z.ZodType<T>,
  options: RequestOptions = {},
): Promise<T> {
  const headers = new Headers({ Accept: "application/json" });
  if (options.body !== undefined) {
    headers.set("Content-Type", "application/json");
  }
  if (options.token) {
    headers.set("Authorization", `Bearer ${options.token}`);
  }

  const response = await fetch(path, {
    method: options.method ?? "GET",
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });
  const text = await response.text();
  let payload: unknown = {};
  if (text) {
    try {
      payload = JSON.parse(text) as unknown;
    } catch {
      throw new ApiError("The server returned an unreadable response.", response.status);
    }
  }

  if (!response.ok) {
    const detail =
      typeof payload === "object" &&
      payload !== null &&
      "detail" in payload &&
      typeof payload.detail === "string"
        ? payload.detail
        : "The request could not be completed.";
    throw new ApiError(detail, response.status);
  }

  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    if (import.meta.env.DEV) {
      console.warn("Unexpected API response", parsed.error.flatten());
    }
    throw new ApiError("The server response did not match the expected format.", response.status);
  }
  return parsed.data;
}

export const api = {
  authenticate(mode: "login" | "register", email: string, password: string) {
    return requestJson<AuthResponse>(`/api/auth/${mode}`, authResponseSchema, {
      method: "POST",
      body: { email, password },
    });
  },

  listLobbies(): Promise<LobbyListResponse> {
    return requestJson("/api/runs/lobbies", lobbyListResponseSchema);
  },

  createRun(token: string, lobbyId: string): Promise<RunResponse> {
    return requestJson("/api/runs", runResponseSchema, {
      method: "POST",
      token,
      body: { lobby_id: lobbyId },
    });
  },

  scoreHistory(token: string, limit = 5): Promise<ScoreHistoryResponse> {
    return requestJson(
      `/api/scores/history?limit=${limit}`,
      scoreHistoryResponseSchema,
      { token },
    );
  },
};
