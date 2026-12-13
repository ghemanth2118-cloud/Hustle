import {
  mockCompleteRevision,
  mockDashboard,
  mockDemoLoad,
  mockDocumentGraph,
  mockDocumentStatus,
  mockGaps,
  mockListDocuments,
  mockQuizAnswer,
  mockQuizStart,
  mockQuizSummary,
  mockRevision,
  mockUpload,
} from './mockData';
import type {
  ApiErrorBody,
  ApiErrorCode,
  CompleteRevisionResponse,
  ConceptCompleteResponse,
  ConceptGuideResponse,
  DashboardResponse,
  DemoLoadResponse,
  DocumentGraphResponse,
  DocumentsResponse,
  DocumentStatusResponse,
  GapsResponse,
  HealthResponse,
  QuizAnswerRequest,
  QuizAnswerResponse,
  QuizStartRequest,
  QuizStartResponse,
  QuizSummaryResponse,
  RevisionResponse,
  UploadResponse,
} from './types';

const configuredApiUrl = import.meta.env.VITE_API_URL;
const API_BASE = (configuredApiUrl || 'http://localhost:8000').replace(/\/+$/, '');
export const USE_MOCK = (import.meta.env.VITE_USE_MOCK ?? 'false') === 'true';

export class ApiError extends Error {
  readonly status: number;
  readonly code: ApiErrorCode;

  constructor(status: number, code: ApiErrorCode, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

function delay(ms = 350): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set('X-Student-Id', '1');
  if (!(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', 'Unable to reach the server. Check your connection and try again.');
  }

  let data: unknown;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const parsed = data as Partial<ApiErrorBody> | null;
    const code = parsed?.error?.code ?? 'INTERNAL_ERROR';
    const message = parsed?.error?.message ?? `Request failed with status ${response.status}.`;
    throw new ApiError(response.status, code, message);
  }

  return data as T;
}

export async function health(): Promise<HealthResponse> {
  if (USE_MOCK) {
    await delay(200);
    return { status: 'ok' };
  }
  return request<HealthResponse>('/health');
}

export async function upload(file: File, subject?: string): Promise<UploadResponse> {
  if (USE_MOCK) {
    await delay(500);
    if (!file.name.toLowerCase().endsWith('.pdf') && file.type !== 'application/pdf') {
      throw new ApiError(400, 'INVALID_FILE', 'Only PDF files are allowed.');
    }
    if (file.size > 20 * 1024 * 1024) {
      throw new ApiError(400, 'INVALID_FILE', 'File exceeds the 20 MB limit.');
    }
    return mockUpload(file, subject);
  }
  const formData = new FormData();
  formData.append('file', file);
  if (subject?.trim()) {
    formData.append('subject', subject.trim());
  }
  return request<UploadResponse>('/upload', { method: 'POST', body: formData });
}

export async function demoLoad(): Promise<DemoLoadResponse> {
  if (USE_MOCK) {
    await delay(400);
    return mockDemoLoad();
  }
  return request<DemoLoadResponse>('/demo/load', { method: 'POST' });
}

export async function listDocuments(): Promise<DocumentsResponse> {
  if (USE_MOCK) {
    await delay(350);
    return { documents: mockListDocuments() };
  }
  return request<DocumentsResponse>('/documents');
}

export async function documentStatus(documentId: number): Promise<DocumentStatusResponse> {
  if (USE_MOCK) {
    await delay(300);
    return mockDocumentStatus(documentId);
  }
  return request<DocumentStatusResponse>(`/documents/${documentId}/status`);
}

export async function documentGraph(documentId: number): Promise<DocumentGraphResponse> {
  if (USE_MOCK) {
    await delay(400);
    const graph = mockDocumentGraph(documentId);
    if (!graph) {
      throw new ApiError(404, 'NOT_FOUND', 'Document not found.');
    }
    return graph;
  }
  return request<DocumentGraphResponse>(`/documents/${documentId}/graph`);
}

export async function conceptGuide(conceptId: number): Promise<ConceptGuideResponse> {
  return request<ConceptGuideResponse>(`/concepts/${conceptId}/guide`);
}

export async function completeConcept(conceptId: number): Promise<ConceptCompleteResponse> {
  return request<ConceptCompleteResponse>(`/concepts/${conceptId}/complete`, {
    method: 'POST',
  });
}

export async function quizStart(payload: QuizStartRequest): Promise<QuizStartResponse> {
  if (USE_MOCK) {
    await delay(400);
    const res = mockQuizStart(payload);
    if (!res) {
      throw new ApiError(404, 'NOT_FOUND', 'Document not found.');
    }
    return res;
  }
  return request<QuizStartResponse>('/quiz/start', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function quizAnswer(payload: QuizAnswerRequest): Promise<QuizAnswerResponse> {
  if (USE_MOCK) {
    await delay(350);
    const res = mockQuizAnswer(payload);
    if (!res) {
      throw new ApiError(422, 'VALIDATION_ERROR', 'Invalid or duplicate quiz answer.');
    }
    return res;
  }
  return request<QuizAnswerResponse>('/quiz/answer', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function quizSummary(sessionId: number): Promise<QuizSummaryResponse> {
  if (USE_MOCK) {
    await delay(350);
    const res = mockQuizSummary(sessionId);
    if (!res) {
      throw new ApiError(404, 'NOT_FOUND', 'Quiz session not found.');
    }
    return res;
  }
  return request<QuizSummaryResponse>(`/quiz/${sessionId}/summary`);
}

export async function gaps(documentId: number): Promise<GapsResponse> {
  if (USE_MOCK) {
    await delay(400);
    const res = mockGaps(documentId);
    if (!res) {
      throw new ApiError(404, 'NOT_FOUND', 'Document not found.');
    }
    return res;
  }
  return request<GapsResponse>(`/gaps/${documentId}`);
}

export async function revision(documentId?: number): Promise<RevisionResponse> {
  if (USE_MOCK) {
    await delay(350);
    return mockRevision();
  }
  const qs = documentId != null ? `?document_id=${documentId}` : '';
  return request<RevisionResponse>(`/revision${qs}`);
}

export async function completeRevision(conceptId: number): Promise<CompleteRevisionResponse> {
  if (USE_MOCK) {
    await delay(300);
    const res = mockCompleteRevision(conceptId);
    if (!res) {
      throw new ApiError(404, 'NOT_FOUND', 'Concept not found.');
    }
    return res;
  }
  return request<CompleteRevisionResponse>(`/revision/${conceptId}/complete`, {
    method: 'POST',
  });
}

export async function dashboard(documentId?: number): Promise<DashboardResponse> {
  if (USE_MOCK) {
    await delay(400);
    return mockDashboard(documentId ?? 1);
  }
  const qs = documentId != null ? `?document_id=${documentId}` : '';
  return request<DashboardResponse>(`/dashboard${qs}`);
}
