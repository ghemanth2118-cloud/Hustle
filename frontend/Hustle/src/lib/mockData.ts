import type {
  CompleteRevisionResponse,
  DashboardResponse,
  DemoLoadResponse,
  DocumentGraphResponse,
  DocumentItem,
  DocumentStatusResponse,
  GapsResponse,
  GraphEdge,
  GraphNode,
  MasteryStatus,
  MistakeType,
  QuizAnswerRequest,
  QuizAnswerResponse,
  QuizQuestion,
  QuizStartRequest,
  QuizStartResponse,
  QuizSummaryResponse,
  RevisionResponse,
  RevisionTodayItem,
  RevisionUpcomingItem,
  RootCauseInfo,
  UploadResponse,
} from './types';

interface InternalQuestion extends QuizQuestion {
  correct_idx: number;
  explanation: string;
  misconceptions: Record<number, string>;
}

interface MockSession {
  id: number;
  documentId: number;
  focusConceptId: number | null;
  totalQuestions: number;
  answeredQuestionIds: number[];
  correctCount: number;
  conceptsTested: Set<number>;
  initialScores: Map<number, number>;
  traceTargetConceptId: number | null;
  probeQueue: number[];
  finished: boolean;
}

const INITIAL_NODES: GraphNode[] = [
  {
    id: 6,
    name: 'Scalars',
    description: 'Quantities described solely by magnitude without direction.',
    mastery: 0.92,
    status: 'green',
    attempts: 4,
    prerequisite_ids: [],
  },
  {
    id: 2,
    name: 'Trigonometry',
    description: 'Sine, cosine, and tangent ratios for right triangles.',
    mastery: 0.88,
    status: 'green',
    attempts: 4,
    prerequisite_ids: [],
  },
  {
    id: 8,
    name: 'Coordinate Frames',
    description: 'Reference axes used to define position and sign conventions.',
    mastery: 0.84,
    status: 'green',
    attempts: 3,
    prerequisite_ids: [],
  },
  {
    id: 11,
    name: 'Units & Dimensions',
    description: 'SI base units and dimensional consistency checks in physics.',
    mastery: 0.5,
    status: 'untested',
    attempts: 0,
    prerequisite_ids: [],
  },
  {
    id: 7,
    name: 'Displacement',
    description: 'Net change in position from start to finish with direction.',
    mastery: 0.58,
    status: 'yellow',
    attempts: 2,
    prerequisite_ids: [6],
  },
  {
    id: 1,
    name: 'Vectors',
    description: 'Quantities with both magnitude and direction, combined geometrically.',
    mastery: 0.32,
    status: 'red',
    attempts: 3,
    prerequisite_ids: [2],
  },
  {
    id: 9,
    name: 'Velocity',
    description: 'Rate of change of displacement over time.',
    mastery: 0.62,
    status: 'yellow',
    attempts: 2,
    prerequisite_ids: [8],
  },
  {
    id: 10,
    name: 'Acceleration',
    description: 'Rate of change of velocity per unit time.',
    mastery: 0.36,
    status: 'red',
    attempts: 2,
    prerequisite_ids: [8],
  },
  {
    id: 3,
    name: 'Vector Components',
    description: 'Decomposing a vector into perpendicular horizontal and vertical parts.',
    mastery: 0.38,
    status: 'red',
    attempts: 2,
    prerequisite_ids: [1, 7],
  },
  {
    id: 5,
    name: 'Kinematic Equations',
    description: 'Constant-acceleration equations relating displacement, velocity, and time.',
    mastery: 0.64,
    status: 'yellow',
    attempts: 2,
    prerequisite_ids: [1, 9],
  },
  {
    id: 12,
    name: 'Free Fall',
    description: 'Vertical motion solely under constant gravitational acceleration.',
    mastery: 0.5,
    status: 'untested',
    attempts: 0,
    prerequisite_ids: [9, 10],
  },
  {
    id: 4,
    name: 'Projectile Motion',
    description: 'Two-dimensional motion combining constant horizontal velocity and gravity.',
    mastery: 0.41,
    status: 'yellow',
    attempts: 2,
    prerequisite_ids: [3, 5],
  },
  {
    id: 13,
    name: 'Relative Velocity',
    description: 'Velocity of an object measured from a moving reference frame.',
    mastery: 0.5,
    status: 'untested',
    attempts: 0,
    prerequisite_ids: [5, 12],
  },
  {
    id: 14,
    name: 'Circular Motion',
    description: 'Motion along a curved path with centripetal acceleration.',
    mastery: 0.5,
    status: 'untested',
    attempts: 0,
    prerequisite_ids: [1, 10],
  },
];

const INITIAL_EDGES: GraphEdge[] = INITIAL_NODES.flatMap((node) =>
  node.prerequisite_ids.map((prereqId) => ({ from: prereqId, to: node.id }))
);

const MOCK_QUESTIONS: InternalQuestion[] = [
  {
    id: 55,
    concept_id: 4,
    concept_name: 'Projectile Motion',
    text: 'A ball is thrown horizontally from a cliff. Ignoring air resistance, which statement about its horizontal velocity is correct?',
    options: [
      'It increases steadily at 9.8 m/s² due to gravity.',
      'It decreases to zero before the ball hits the ground.',
      'It remains constant throughout the flight.',
      'It equals the vertical velocity at the midpoint.',
    ],
    difficulty: 2,
    correct_idx: 2,
    explanation: 'Horizontal and vertical motions are independent; gravity only acts vertically.',
    misconceptions: {
      0: 'You applied gravitational acceleration to the horizontal component, which has zero net force.',
      1: 'You treated horizontal velocity as fading over time without any horizontal drag force.',
      3: 'You assumed the horizontal and vertical components must equalize halfway down.',
    },
  },
  {
    id: 56,
    concept_id: 3,
    concept_name: 'Vector Components',
    text: 'A velocity vector of 10 m/s points 30° above the horizontal. How do you find its horizontal component?',
    options: [
      '10 × sin(30°)',
      '10 × cos(30°)',
      '10 / cos(30°)',
      '10 × tan(30°)',
    ],
    difficulty: 1,
    correct_idx: 1,
    explanation: 'The adjacent side to the 30° angle uses cosine: v_x = v cos(θ).',
    misconceptions: {
      0: 'You swapped sine and cosine when projecting onto the adjacent horizontal axis.',
      2: 'You divided by cosine instead of multiplying the magnitude by cos(θ).',
      3: 'You used tangent, which relates opposite to adjacent rather than projecting the hypotenuse.',
    },
  },
  {
    id: 57,
    concept_id: 1,
    concept_name: 'Vectors',
    text: 'Two perpendicular forces of 3 N east and 4 N north act on a block. What is the magnitude of the resultant force?',
    options: ['7 N', '1 N', '5 N', '12 N'],
    difficulty: 1,
    correct_idx: 2,
    explanation: 'Perpendicular vectors combine via the Pythagorean theorem: √(3² + 4²) = 5 N.',
    misconceptions: {
      0: 'You added vector magnitudes directly as scalars instead of accounting for their 90° angle.',
      1: 'You subtracted the magnitudes as if the vectors pointed in opposite directions.',
      3: 'You multiplied the magnitudes rather than combining perpendicular components.',
    },
  },
  {
    id: 58,
    concept_id: 5,
    concept_name: 'Kinematic Equations',
    text: 'An object starts from rest and accelerates at 4 m/s² for 3 s. How far does it travel?',
    options: ['12 m', '18 m', '24 m', '36 m'],
    difficulty: 2,
    correct_idx: 1,
    explanation: 'Using s = ut + ½at² with u = 0 gives ½ × 4 × 3² = 18 m.',
    misconceptions: {
      0: 'You calculated v = at (12 m/s) instead of integrating velocity for displacement.',
      2: 'You forgot the ½ factor in s = ½at².',
      3: 'You squared the acceleration instead of the time interval.',
    },
  },
  {
    id: 59,
    concept_id: 9,
    concept_name: 'Velocity',
    text: 'What does the slope of a position-versus-time graph represent at a given instant?',
    options: [
      'Instantaneous acceleration',
      'Total distance traveled',
      'Instantaneous velocity',
      'Net force on the object',
    ],
    difficulty: 1,
    correct_idx: 2,
    explanation: 'Velocity is the rate of change of position with respect to time (Δx/Δt).',
    misconceptions: {
      0: 'Acceleration is the slope of a velocity-time graph, not a position-time graph.',
      1: 'Distance is read from path length, whereas slope measures rate of change.',
      3: 'Force depends on mass and acceleration rather than position slope directly.',
    },
  },
  {
    id: 60,
    concept_id: 10,
    concept_name: 'Acceleration',
    text: 'A car moving east slows down smoothly from 20 m/s to 8 m/s. Which direction is its acceleration?',
    options: ['East', 'West', 'North', 'Zero'],
    difficulty: 2,
    correct_idx: 1,
    explanation: 'Slowing down means acceleration points opposite to velocity (west).',
    misconceptions: {
      0: 'You assumed acceleration always points in the same direction as motion.',
      2: 'A change in speed along a line cannot produce perpendicular acceleration.',
      3: 'The speed changed, so acceleration cannot be zero.',
    },
  },
  {
    id: 61,
    concept_id: 7,
    concept_name: 'Displacement',
    text: 'A runner completes one full 400 m lap on an oval track and returns to the start. What is their net displacement?',
    options: ['400 m', '200 m', '0 m', '800 m'],
    difficulty: 1,
    correct_idx: 2,
    explanation: 'Displacement depends only on initial and final positions, which are identical here.',
    misconceptions: {
      0: 'You reported total distance traveled rather than net change in position.',
      1: 'You halved the path length instead of comparing start and end points.',
      3: 'You doubled the track length.',
    },
  },
  {
    id: 62,
    concept_id: 2,
    concept_name: 'Trigonometry',
    text: 'In a right triangle with hypotenuse 10 and angle θ = 60°, what is the opposite side length?',
    options: ['10 cos(60°)', '10 sin(60°)', '10 / sin(60°)', '10 tan(60°)'],
    difficulty: 1,
    correct_idx: 1,
    explanation: 'sin(θ) = opposite / hypotenuse, so opposite = hypotenuse × sin(θ).',
    misconceptions: {
      0: 'Cosine gives the adjacent side, not the opposite side.',
      2: 'Dividing by sin(θ) solves for the hypotenuse when the opposite side is known.',
      3: 'Tangent relates opposite to adjacent, not to the hypotenuse.',
    },
  },
  {
    id: 63,
    concept_id: 12,
    concept_name: 'Free Fall',
    text: 'A stone is tossed straight upward. At its highest point, what are its velocity and acceleration?',
    options: [
      'v = 0, a = 0',
      'v = 0, a = 9.8 m/s² downward',
      'v = 9.8 m/s, a = 0',
      'v = 0, a = 9.8 m/s² upward',
    ],
    difficulty: 2,
    correct_idx: 1,
    explanation: 'Velocity briefly reaches zero at the peak, while gravity continues pulling downward.',
    misconceptions: {
      0: 'You assumed acceleration stops whenever velocity passes through zero.',
      2: 'At the peak the stone reverses direction, so instantaneous velocity is zero.',
      3: 'Gravity always acts downward, never upward.',
    },
  },
  {
    id: 64,
    concept_id: 13,
    concept_name: 'Relative Velocity',
    text: 'Train A moves east at 60 km/h and Train B moves east at 40 km/h. What is Train A’s velocity relative to Train B?',
    options: ['100 km/h east', '20 km/h east', '20 km/h west', '40 km/h east'],
    difficulty: 2,
    correct_idx: 1,
    explanation: 'v_A|B = v_A - v_B = 60 - 40 = 20 km/h east.',
    misconceptions: {
      0: 'You added velocities as if the trains were moving in opposite directions.',
      2: 'You reversed the subtraction order (v_B - v_A).',
      3: 'You took Train B’s ground speed instead of the relative difference.',
    },
  },
];

function stripCorrectIdx(q: InternalQuestion): QuizQuestion {
  return {
    id: q.id,
    concept_id: q.concept_id,
    concept_name: q.concept_name,
    text: q.text,
    options: [...q.options],
    difficulty: q.difficulty,
  };
}

function statusFromScore(score: number, attempts: number): MasteryStatus {
  if (attempts === 0) return 'untested';
  if (score < 0.4) return 'red';
  if (score < 0.7) return 'yellow';
  return 'green';
}

function clamp(v: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, v));
}

// Mutable in-memory mock store so user flows stay consistent across pages
const docStartTimes = new Map<number, number>([[1, Date.now() - 20_000]]);
let nextDocId = 7;
let nextSessionId = 21;

const documents: DocumentItem[] = [
  {
    id: 1,
    title: 'Kinematics.pdf',
    subject: 'Physics',
    status: 'ready',
    concept_count: INITIAL_NODES.length,
    created_at: '2026-12-12T08:00:00Z',
  },
];

const graphsByDoc = new Map<number, { nodes: GraphNode[]; edges: GraphEdge[] }>([
  [1, { nodes: INITIAL_NODES.map((n) => ({ ...n })), edges: INITIAL_EDGES.map((e) => ({ ...e })) }],
]);

let revisionToday: RevisionTodayItem[] = [
  {
    concept_id: 1,
    name: 'Vectors',
    mastery: 0.32,
    status: 'red',
    due_at: '2026-12-12T00:00:00Z',
    reason: 'Low mastery, root cause of 2 weak topics',
    estimated_minutes: 20,
  },
  {
    concept_id: 3,
    name: 'Vector Components',
    mastery: 0.38,
    status: 'red',
    due_at: '2026-12-12T00:00:00Z',
    reason: 'Prerequisite for Projectile Motion',
    estimated_minutes: 15,
  },
];

let revisionUpcoming: RevisionUpcomingItem[] = [
  {
    concept_id: 4,
    name: 'Projectile Motion',
    due_at: '2026-12-13T00:00:00Z',
    status: 'yellow',
    estimated_minutes: 10,
  },
  {
    concept_id: 5,
    name: 'Kinematic Equations',
    due_at: '2026-12-14T00:00:00Z',
    status: 'yellow',
    estimated_minutes: 10,
  },
  {
    concept_id: 10,
    name: 'Acceleration',
    due_at: '2026-12-15T00:00:00Z',
    status: 'red',
    estimated_minutes: 20,
  },
];

const recentActivity: { type: string; text: string; at: string }[] = [
  { type: 'quiz', text: 'Finished quiz: 6/10', at: '2026-12-12T09:30:00Z' },
  { type: 'diagnosis', text: 'Root cause flagged: Vectors', at: '2026-12-12T09:30:00Z' },
  { type: 'upload', text: 'Mapped Kinematics.pdf (14 concepts)', at: '2026-12-12T08:05:00Z' },
];

const sessions = new Map<number, MockSession>();

export function mockUpload(file: File, subject?: string): UploadResponse {
  const id = nextDocId++;
  const newDoc: DocumentItem = {
    id,
    title: file.name,
    subject: subject?.trim() || null,
    status: 'extracting',
    concept_count: INITIAL_NODES.length,
    created_at: new Date().toISOString(),
  };
  documents.unshift(newDoc);
  docStartTimes.set(id, Date.now());
  graphsByDoc.set(id, {
    nodes: INITIAL_NODES.map((n) => ({ ...n, mastery: 0.5, status: 'untested', attempts: 0 })),
    edges: INITIAL_EDGES.map((e) => ({ ...e })),
  });
  return { document_id: id, status: 'extracting' };
}

export function mockDemoLoad(): DemoLoadResponse {
  docStartTimes.set(1, Date.now());
  const doc = documents.find((d) => d.id === 1);
  if (doc) {
    doc.status = 'ready';
  }
  return { document_id: 1, status: 'ready' };
}

export function mockListDocuments(): DocumentItem[] {
  return documents.map((d) => ({ ...d }));
}

export function mockDocumentStatus(docId: number): DocumentStatusResponse {
  const doc = documents.find((d) => d.id === docId);
  if (!doc) {
    return {
      document_id: docId,
      status: 'failed',
      step: 'Reading PDF',
      progress: 0,
      error_message: 'Document not found.',
    };
  }
  const startedAt = docStartTimes.get(docId) ?? 0;
  const elapsedMs = Date.now() - startedAt;

  if (elapsedMs < 1800) {
    return { document_id: docId, status: 'uploaded', step: 'Reading PDF', progress: 0.15, error_message: null };
  }
  if (elapsedMs < 3600) {
    return { document_id: docId, status: 'extracting', step: 'Finding concepts', progress: 0.35, error_message: null };
  }
  if (elapsedMs < 5600) {
    return {
      document_id: docId,
      status: 'extracting',
      step: 'Mapping prerequisites',
      progress: 0.6,
      error_message: null,
    };
  }
  if (elapsedMs < 7600) {
    return {
      document_id: docId,
      status: 'questions_pending',
      step: 'Preparing questions',
      progress: 0.85,
      error_message: null,
    };
  }
  doc.status = 'ready';
  return { document_id: docId, status: 'ready', step: 'Ready', progress: 1, error_message: null };
}

export function mockDocumentGraph(docId: number): DocumentGraphResponse | null {
  const graph = graphsByDoc.get(docId);
  if (!graph) return null;
  return {
    document_id: docId,
    nodes: graph.nodes.map((n) => ({ ...n, prerequisite_ids: [...n.prerequisite_ids] })),
    edges: graph.edges.map((e) => ({ ...e })),
  };
}

export function mockQuizStart(req: QuizStartRequest): QuizStartResponse | null {
  const graph = graphsByDoc.get(req.document_id);
  if (!graph) return null;

  const total =
    req.total_questions ??
    (req.concept_id != null
      ? Math.max(1, MOCK_QUESTIONS.filter((q) => q.concept_id === req.concept_id).length)
      : MOCK_QUESTIONS.length);
  const sessionId = nextSessionId++;
  const initialScores = new Map<number, number>();
  for (const node of graph.nodes) {
    initialScores.set(node.id, node.mastery);
  }

  let firstQuestion = MOCK_QUESTIONS[0];
  if (req.concept_id != null) {
    const match = MOCK_QUESTIONS.find((q) => q.concept_id === req.concept_id);
    if (match) firstQuestion = match;
  }

  const session: MockSession = {
    id: sessionId,
    documentId: req.document_id,
    focusConceptId: req.concept_id,
    totalQuestions: total,
    answeredQuestionIds: [],
    correctCount: 0,
    conceptsTested: new Set<number>(),
    initialScores,
    traceTargetConceptId: null,
    probeQueue: [],
    finished: false,
  };
  sessions.set(sessionId, session);

  return {
    session_id: sessionId,
    progress: { answered: 0, total },
    question: stripCorrectIdx(firstQuestion),
  };
}

export function mockQuizAnswer(req: QuizAnswerRequest): QuizAnswerResponse | null {
  const session = sessions.get(req.session_id);
  const graph = session ? graphsByDoc.get(session.documentId) : undefined;
  if (!session || !graph) return null;

  const question = MOCK_QUESTIONS.find((q) => q.id === req.question_id);
  if (!question) return null;

  if (session.answeredQuestionIds.includes(req.question_id)) {
    return null;
  }

  const node = graph.nodes.find((n) => n.id === question.concept_id);
  if (!node) return null;

  const isCorrect = req.chosen_idx === question.correct_idx;
  const before = Number(node.mastery.toFixed(2));
  const delta = isCorrect ? 0.14 : -0.15;
  const after = Number(clamp(before + delta, 0.08, 0.98).toFixed(2));
  node.mastery = after;
  node.attempts += 1;
  node.status = statusFromScore(after, node.attempts);

  session.answeredQuestionIds.push(req.question_id);
  session.conceptsTested.add(question.concept_id);
  if (isCorrect) session.correctCount += 1;

  // Trace mode simulation for Projectile Motion -> Vector Components -> Vectors
  let rootCause: RootCauseInfo | null = null;
  if (!isCorrect) {
    if (session.traceTargetConceptId == null && node.prerequisite_ids.length > 0) {
      session.traceTargetConceptId = node.id;
      if (node.id === 4) {
        session.probeQueue = [3, 1];
      } else {
        session.probeQueue = [...node.prerequisite_ids];
      }
    }

    if (node.id === 4) {
      const vectorsNode = graph.nodes.find((n) => n.id === 1);
      if (vectorsNode) {
        rootCause = {
          concept_id: vectorsNode.id,
          name: vectorsNode.name,
          mastery: vectorsNode.mastery,
          status: vectorsNode.status,
          path: [
            { id: 1, name: 'Vectors' },
            { id: 3, name: 'Vector Components' },
            { id: 4, name: 'Projectile Motion' },
          ],
        };
      }
    } else if (node.id === 3) {
      const vectorsNode = graph.nodes.find((n) => n.id === 1);
      if (vectorsNode) {
        rootCause = {
          concept_id: vectorsNode.id,
          name: vectorsNode.name,
          mastery: vectorsNode.mastery,
          status: vectorsNode.status,
          path: [
            { id: 1, name: 'Vectors' },
            { id: 3, name: 'Vector Components' },
          ],
        };
      }
    }
  } else if (session.traceTargetConceptId === node.id) {
    session.traceTargetConceptId = null;
    session.probeQueue = [];
  }

  // Pick next unseen question
  let nextQuestion: InternalQuestion | undefined;
  const unseen = MOCK_QUESTIONS.filter((q) => !session.answeredQuestionIds.includes(q.id));

  if (session.answeredQuestionIds.length < session.totalQuestions && unseen.length > 0) {
    while (session.probeQueue.length > 0 && !nextQuestion) {
      const probeConceptId = session.probeQueue.shift()!;
      nextQuestion = unseen.find((q) => q.concept_id === probeConceptId);
    }
    if (!nextQuestion && session.focusConceptId != null) {
      nextQuestion = unseen.find((q) => q.concept_id === session.focusConceptId) ?? unseen[0];
    }
    if (!nextQuestion) {
      nextQuestion = unseen[0];
    }
  }

  const finished =
    !nextQuestion || session.answeredQuestionIds.length >= session.totalQuestions;
  session.finished = finished;

  if (finished) {
    recentActivity.unshift({
      type: 'quiz',
      text: `Finished quiz: ${session.correctCount}/${session.answeredQuestionIds.length}`,
      at: new Date().toISOString(),
    });
  }

  return {
    is_correct: isCorrect,
    correct_idx: question.correct_idx,
    explanation: question.explanation,
    misconception: isCorrect
      ? null
      : (question.misconceptions[req.chosen_idx ?? 0] ??
        'Review this concept and its prerequisites before retrying.'),
    mastery: {
      concept_id: node.id,
      before,
      after,
      status: node.status,
    },
    root_cause: isCorrect ? null : rootCause,
    progress: {
      answered: session.answeredQuestionIds.length,
      total: session.totalQuestions,
    },
    finished,
    next_question: finished || !nextQuestion ? null : stripCorrectIdx(nextQuestion),
  };
}

export function mockQuizSummary(sessionId: number): QuizSummaryResponse | null {
  const session = sessions.get(sessionId);
  const graph = session ? graphsByDoc.get(session.documentId) : undefined;
  if (!session || !graph) return null;

  const newlyRed: { id: number; name: string; mastery: number }[] = [];
  const improved: { id: number; name: string; before: number; after: number }[] = [];

  for (const conceptId of session.conceptsTested) {
    const node = graph.nodes.find((n) => n.id === conceptId);
    if (!node) continue;
    const before = session.initialScores.get(conceptId) ?? 0.5;
    if (node.status === 'red' && before >= 0.4) {
      newlyRed.push({ id: node.id, name: node.name, mastery: node.mastery });
    } else if (node.mastery > before) {
      improved.push({ id: node.id, name: node.name, before, after: node.mastery });
    }
  }

  return {
    session_id: session.id,
    document_id: session.documentId,
    score: {
      correct: session.correctCount,
      total: session.answeredQuestionIds.length,
    },
    concepts_tested: session.conceptsTested.size,
    newly_red: newlyRed,
    improved,
  };
}

export function mockGaps(docId: number): GapsResponse | null {
  const graph = graphsByDoc.get(docId);
  if (!graph) return null;

  const weakOrBelowHalf = graph.nodes.filter(
    (n) => n.attempts > 0 && (n.status === 'red' || n.mastery < 0.5)
  );

  const mistakeMap: Record<number, MistakeType | null> = {
    4: 'conceptual',
    3: 'calculation',
    1: 'conceptual',
    10: null,
  };

  return {
    document_id: docId,
    gaps: weakOrBelowHalf.map((node) => {
      const rootNode =
        node.id === 4 || node.id === 3
          ? graph.nodes.find((n) => n.id === 1) ?? null
          : null;
      return {
        concept_id: node.id,
        name: node.name,
        mastery: node.mastery,
        status: node.status,
        root_cause: rootNode
          ? { concept_id: rootNode.id, name: rootNode.name, mastery: rootNode.mastery }
          : null,
        mistake_type: mistakeMap[node.id] ?? 'conceptual',
        suggested_action: rootNode
          ? `Review ${rootNode.name} first, then retry ${node.name}.`
          : `Review ${node.name} and retry easier questions.`,
      };
    }),
  };
}

export function mockRevision(): RevisionResponse {
  return {
    today: revisionToday.map((item) => ({ ...item })),
    upcoming: revisionUpcoming.map((item) => ({ ...item })),
  };
}

export function mockCompleteRevision(conceptId: number): CompleteRevisionResponse | null {
  const target = revisionToday.find((item) => item.concept_id === conceptId);
  const nextReview = new Date(Date.now() + 3 * 24 * 60 * 60 * 1000).toISOString();
  if (target) {
    revisionToday = revisionToday.filter((item) => item.concept_id !== conceptId);
    revisionUpcoming = [
      {
        concept_id: target.concept_id,
        name: target.name,
        due_at: nextReview,
        status: target.status,
        estimated_minutes: target.estimated_minutes,
      },
      ...revisionUpcoming.filter((item) => item.concept_id !== conceptId),
    ];
    recentActivity.unshift({
      type: 'revision',
      text: `Reviewed ${target.name}`,
      at: new Date().toISOString(),
    });
  }
  return {
    concept_id: conceptId,
    next_review: nextReview,
  };
}

export function mockDashboard(docId = 1): DashboardResponse {
  const graph = graphsByDoc.get(docId) ?? graphsByDoc.get(1)!;
  const counts = { green: 0, yellow: 0, red: 0, untested: 0 };
  let weightedSum = 0;

  for (const node of graph.nodes) {
    counts[node.status] += 1;
    weightedSum += node.attempts > 0 ? node.mastery : 0;
  }

  const total = graph.nodes.length || 1;
  const readinessValue =
    docId === 1 && counts.green === 3 && counts.yellow === 4 && counts.red === 3
      ? 58
      : Math.round((weightedSum / total) * 100);

  return {
    readiness: { value: readinessValue, label: 'estimate' },
    counts,
    streak_days: 2,
    today_tasks: revisionToday.length,
    mastery_trend: [
      { date: '2026-12-06', average: 0.36 },
      { date: '2026-12-07', average: 0.39 },
      { date: '2026-12-08', average: 0.42 },
      { date: '2026-12-09', average: 0.45 },
      { date: '2026-12-10', average: 0.48 },
      { date: '2026-12-11', average: 0.52 },
      { date: '2026-12-12', average: 0.58 },
    ],
    recent_activity: recentActivity.slice(0, 5),
  };
}
