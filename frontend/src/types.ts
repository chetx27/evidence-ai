export type CasePayload = {
  case_id: string;
  corpus_label: string;
  disclaimer: string;
  standing_disclaimer: string;
  pack_id: string;
  pack_version: string;
  schema_version: string;
  extractor_id: string;
  preregistration_id: string;
  registered_questions: string[];
  counts: Record<string, number> | null;
  run_status: string;
  duration_seconds: string | null;
  triage_conflicts: number;
  seed: number | null;
};

export type DocumentSummary = {
  document_id: string;
  external_key: string;
  doc_type: string | null;
  trial_id: string | null;
  language: string | null;
  document_date: string | null;
  content_hash: string;
  byte_length: number;
  warnings: string[];
  limitations: string[];
};

export type SpanRecord = {
  span_id: string;
  char_start: number;
  char_end: number;
  text: string;
  role: string;
  boilerplate: boolean;
};

export type Confidence = {
  value: number | null;
  function: string;
  inputs_used: string[];
  inputs_excluded: string[];
  calibration: string;
  calibration_note: string;
};

export type ClaimRecord = {
  claim_id: string;
  predicate: string;
  raw_token: string;
  canonical_value: string;
  dimension: string;
  span_id: string;
  assertion_time: string | null;
  valid_time_start: string | null;
  valid_time_end: string | null;
  valid_time_uncertainty: string;
  frame_id: string;
  extractor_id: string;
  confidence: Confidence;
  extraction_note: string;
};

export type DocumentDetail = DocumentSummary & {
  text: string;
  page: null;
  page_note: string;
  bounding_box: null;
  spans: SpanRecord[];
  claims: ClaimRecord[];
};

export type ContradictionSummary = {
  assessment_id: string;
  trial_id: string;
  predicate: string;
  subtype: string;
  raw_token_a: string;
  raw_token_b: string;
  canonical_a: string;
  canonical_b: string;
  abs_difference: string | null;
  tolerance: string | null;
  rationale: string;
};

export type ContradictionSide = {
  claim_id: string;
  document_id: string;
  external_key: string;
  doc_type: string;
  content_hash: string;
  predicate: string;
  raw_token: string;
  canonical_value: string;
  char_start: number;
  char_end: number;
  span_text: string;
  confidence: Confidence;
};

export type ContradictionDetail = {
  assessment_id: string;
  method: string;
  subtype: string;
  rationale: string;
  abs_difference: string | null;
  tolerance: string | null;
  valid_time_relation: string;
  left: ContradictionSide;
  right: ContradictionSide;
};

export type Quotation = {
  text: string;
  span_id: string;
  document_id: string;
  external_key: string;
  content_hash: string;
  char_start: number;
  char_end: number;
  verifier_pass: boolean;
  verifier_method: string;
};

export type AnswerPayload = {
  answer_id: string;
  question: string;
  state: string;
  state_definition: string;
  reason: string;
  persisted: boolean;
  audit_note: string;
  quotations: Quotation[];
  what_would_change: string;
  system_notes: string[];
  limitations: string[];
  pair_assessments: { assessment_id: string; subtype: string; rationale: string }[];
};

export type Rate = { numerator: number; denominator: number; value: string } | null;

export type ExplorerClaim = ClaimRecord & {
  trial_id: string;
  document_id: string;
  external_key: string;
  doc_type: string | null;
  span_text: string;
  modality: string;
  polarity: string;
  hedging: string;
  unit_kind: string;
};

export type ClaimListPayload = {
  note: string;
  trial_id: string | null;
  predicate: string | null;
  assertion_time_lte: string | null;
  facets: { trials: string[]; predicates: string[] };
  claims: ExplorerClaim[];
};

export type CoverageRow = {
  document_id: string;
  external_key: string;
  doc_type: string | null;
  trial_id: string | null;
  expected: string[];
  present: string[];
  missing: string[];
};

export type CoveragePayload = {
  note: string;
  pack_id: string;
  pack_version: string;
  documents: CoverageRow[];
  gaps: CoverageRow[];
  missing_slots: number;
  documents_with_gaps: number;
  assertion_time_lte: string | null;
  as_of_note: string | null;
};

export type TimelineInterval = {
  valid_time_start: string;
  valid_time_end: string;
  valid_time_uncertainty: string;
  claim_count: number;
  predicates: string[];
};

export type TimelineAssertion = {
  document_id: string;
  external_key: string;
  doc_type: string | null;
  document_date: string | null;
  document_date_uncertainty: string | null;
};

export type TimelineTrial = {
  trial_id: string;
  entity_id: string | null;
  intervals: TimelineInterval[];
  unselected: {
    claim_id: string;
    predicate: string;
    external_key: string | null;
    valid_time_uncertainty: string | null;
  }[];
  assertions: TimelineAssertion[];
};

export type TimelinePayload = {
  note: string;
  trials: TimelineTrial[];
  assertion_time_lte: string | null;
  as_of_note: string | null;
};

export type SearchHit = {
  rank: number;
  score: string;
  claim_id: string;
  trial_id: string;
  predicate: string;
  document_id: string;
  external_key: string;
  doc_type: string | null;
  span_text: string;
  assertion_time: string | null;
};

export type SearchPayload = {
  note: string;
  method: string;
  query: string;
  parameters: { k1: string; b: string };
  token_count: number;
  hits: SearchHit[];
  reason?: string;
};

export type RetrievalQuestion = {
  question: string;
  predicate: string;
  trial_id: string;
  hit_at_k: boolean;
  top_claim_ids: string[];
};

export type RetrievalPayload = {
  preregistration_id: string;
  method: string;
  k: number;
  fixture_role: string;
  hits: number;
  questions_scored: number;
  note: string;
  questions: RetrievalQuestion[];
};

export type EventRow = {
  event_id: string;
  event_type: string;
  system_time: string;
  object_id: string;
};

export type EventPage = {
  note: string;
  counts: { event_type: string; count: number }[];
  total: number;
  limit: number;
  offset: number;
  event_type: string | null;
  events: EventRow[];
};

export type EventDetail = EventRow & {
  schema_version: string;
  correlation_id: string;
  payload: Record<string, unknown>;
};

export type ProvenancePayload = {
  note: string;
  sources: {
    source_id: string;
    name: string;
    source_type: string;
    reliability_estimate: number | null;
    reliability_note: string;
  }[];
  observations: { status: string; count: number }[];
  lineage: {
    edge_id: string;
    relation: string;
    surviving_document_version_id: string;
    duplicate_relative_path: string;
    content_hash: string;
  }[];
  supersessions: {
    supersession_id: string;
    document_id: string;
    older_document_version_id: string;
    newer_document_version_id: string;
  }[];
};

export type CaseExport = {
  type: string;
  schema_version: string;
  signature: null;
  signature_note: string;
  corpus_label: string;
  case_id: string;
  claim_count: number;
  contradiction_count: number;
  missing_slots: number;
  gaps: CoverageRow[];
};

export type EntityRecord = {
  entity_id: string;
  entity_type: string;
  canonical_name: string;
  trial_id: string;
  resolution_state: string;
  resolution_method: string;
  resolution_confidence: number | null;
  resolution_note: string;
  claim_count: number;
};

export type EntityDetail = EntityRecord & {
  claims: ExplorerClaim[];
};

export type EvaluationPayload = {
  fixture: string;
  fixture_role: string;
  corpus_label: string;
  directional_expectation_met: boolean;
  methods: Record<
    string,
    {
      tp: number;
      fp: number;
      tn: number;
      fn: number;
      false_conflict_rate: Rate;
      recall: Rate;
      precision: Rate;
    }
  >;
  extraction: Record<string, number>;
  not_measured: { metric: string; reason: string }[];
  quotation_check: {
    shipped_quotations: number;
    verifier_pass: number;
    pass_rate: Rate;
    note: string;
  };
};
