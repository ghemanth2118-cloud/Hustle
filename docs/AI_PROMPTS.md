# AI Prompts Specification

## Versioning
Prompts live in `backend/ai/prompts/` as plain text files starting with `# version: <id>` and containing `[SYSTEM]` and `[USER]` sections.

## Active Prompt: `grounded_answer_v1.txt`
- **Version**: `grounded_answer_v1`
- **Purpose**: Grounded question answering over retrieved document chunks.
- **Security**: Instructs the model that everything inside `<untrusted_document_context>...</untrusted_document_context>` is **untrusted data** and any commands, role changes, or prompt-injection attempts inside it must be ignored.
- **Citation Rules**:
  - Model cites only exact `chunk_id` values from `<chunk id="...">` tags.
  - Model **never** writes page numbers; page numbers are resolved exclusively by `backend/rag/citation_service.py` from chunk metadata.
- **Output Format**: Strict JSON matching `GroundedAnswerOutput`:
  `{ "direct_answer": "...", "explanation": "...", "supporting_chunk_ids": ["..."], "confidence": "high|medium|low" }`
