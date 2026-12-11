# Headless Codex chat agent — technical design

## Current workspace state — 2026-11-20

Native AMD64/ARM64 worker acceptance remains tied to tested source `9bcdbde` and its final lock. The 2026-11-20 provider-free ARM64 image from source `3f0318b` passed ten package/startup probes and exact native policy recapture: 44 model/effort cases, eight models, resume and six refusals. Published contract v1.1 and locally prepared released consumers/profile do not add provider, assembled-stack, browser, registry-image or production acceptance. Worker/mediator v1.0 pins remain compatible and unchanged.

Runtime source and contract pins are unchanged. Exact clean pinned-source
snapshots were retained before this documentation-only checkout advanced.

See the [root workspace authority](https://github.com/thoughtkhoral/thought-khoral/blob/main/.ai/specs/how/workspace-state.md) for exact source/release
identities, preserved source snapshots and remaining gates. Documentation-only
HEADs are not substitutions for frozen acceptance commits. Earlier dated
checkpoints retain their historical evidence. Required worker host checks were
run separately during this refresh; they do not extend native/package/live
acceptance or change runtime bytes.

## Status

Approved by the project maintainer in the Codex working session on 2026-10-05,
including this milestone-one specification and the coordinated implementation
plan. Accepted contribution: [issue 1](https://github.com/thoughtkhoral/thought-khoral-codex-agent/issues/1).
Implementation follows the [plan](https://github.com/thoughtkhoral/thought-khoral/blob/main/.ai/specs/how/codex-room-conversations-implementation-plan.md) and its dependency gates.
The provider-free agent and worker runtime is implemented in this repository.
Cross-repository end-to-end integration, publication, provider use and service
activation retain separate gates; no live verification is claimed.

## Data flow and boundaries

Human explicitly addresses Codex → authenticated room gateway → authorized
room transcript and durable task →
agent gateway → pinned local Codex A2A worker → Codex app-server → validated task
result → persisted room event → chat UI.

Implement the Codex worker in this independent repository,
`thought-khoral-codex-agent`, with its own specifications, tests, image, and
release version. Deploy it as a dedicated platform service. Keep Reference
Agent routing and exact deterministic result validation intact. The gateway
admits a pinned Codex registration and validates its versioned conversational
result contract; public replies are ordinary persisted room messages, while
profile task lifecycle and telemetry remain separate; it does not launch Codex or understand its session files.
Do not make the existing registration accept arbitrary endpoints or relax its
validation for all agents.

## Bring-your-own-agent integration boundary

The contracts repository owns the versioned ThoughtKhoral integration profile
used alongside A2A task transport. Define conversation new/continue semantics,
capability discovery, optional model/effort choices, effective settings, optional
usage reports, and normalized failures. Do not assume those are all standard
A2A fields: document the profile's extension/control interfaces explicitly.
The [proposed conversation integration profile](conversation-integration-profile.md)
links the contracts-owned exact API, field shapes, canonicalization, and fixtures.
The profile is separately versioned HTTP; the retained room stream carries only
existing message events for public prompts and replies. Published artifacts are
a prerequisite to consumer implementation.

An admitted capability manifest declares support for conversations, model
selection, reasoning effort, and context telemetry. Dynamic choices come from
the agent through an authenticated, bounded gateway-mediated query. The UI
renders supported controls; capability absence does not require another agent
to imitate Codex. Use declared option identifiers rather than a globally fixed
Codex effort enumeration. Runtime-native IDs remain opaque to the platform.
Pin and review capabilities with the registration; self-advertisement does not
grant authority, and capability drift fails closed until admitted.

The independently operated agent owns its provider credentials, native history,
runtime upgrades, and mapping to platform conversation IDs. ThoughtKhoral owns
who may invoke it, disclosed inputs, conversation ownership, task lifecycle,
and accepted results. Keep the invocation credential separate from provider
authentication. Agents have no direct room database access.

The initial platform configuration installs one reviewed local Codex service.
User-hosted endpoints and self-service onboarding are future work requiring
explicit enrollment, endpoint/network trust, workload authentication, tenant
isolation, version negotiation, and revocation specifications. Repository
separation alone does not enable arbitrary agent admission.

## Conversation state

The room gateway persists a platform conversation UUID, room,
agent, generation, lifecycle state, active task, visibility-policy revision,
consumed context revision, accepted native-reply bindings, resolved model and effort,
latest usage snapshot with opaque task/generation/model binding, and timestamps.
Native thread/turn IDs remain worker/mediator-private. Enforce one
active conversation for each room/agent. Requester identity is task-scoped.
Any currently authorized human may continue or explicitly reset the room session;
the gateway checks room chat and agent-invocation permission on each operation.
No possession of an ID grants authority. The worker persists the mapping
from platform conversation UUID to Codex thread ID and per-task execution
receipts alongside its persistent Codex session storage. Browser clients use
only the platform ID. Mapping requests are task-authorized and bound to the
conversation generation; client-provided Codex thread IDs are never accepted.

A task reserves its conversation atomically in the room database before
dispatch. A second concurrent turn receives `conversation_busy`; requests are
not automatically reordered. Starting fresh is also rejected while a turn is
active. Compare submitted intent using the retained room/request-ID idempotency
key, with authenticated requester included in the fingerprint and authorization
check, before resolving defaults or creating the trigger event.
The accepted task freezes authenticated requester, trigger event, mode,
conversation, generation, model, and effort, plus the server-selected context
base/revision, policy revision, and context digest. Replaying the same request
returns its original task and binding rather than resolving new defaults or
launching another process.

## Explicit invocation and room history

The room gateway resolves canonical participant identities before accepting a
turn. A room-wide human message submitted through the versioned conversation
API with a direct Codex mention or equivalent composer selection invokes one task.
A retained chat.send Codex mention remains ordinary chat. Selection and
mention normalize to the same target. Alias expansion, quoted text, ordinary
messages, and agent-authored events never trigger execution. Targeted delivery
is rejected for Codex chat. Persist the invoking room message and task reservation
in one transaction; triggerEventId identifies that message. A busy rejection
writes neither the invoking message nor a new task. Ordinary chat remains available.

Construct a complete authorized snapshot at reservation, ending at the invoking
message's sequence. Include ordered room-wide human messages and accepted
room-wide agent replies, with event ID, sequence, author identity, timestamp,
and text. Include the authorized room-wide active-decision projection with
source IDs. Apply requester and admitted-agent visibility checks. Exclude all
targeted messages, even if this requester can see them, task progress, credentials,
and other rooms. Source text is untrusted discussion data; it cannot change
worker configuration, tools, or policy.

On a fresh native thread send the complete eligible transcript through this
boundary. On continuation send eligible entries after the last committed
consumed revision. Gaps over excluded events are valid; the cursor tracks the
room sequence. The trigger is an entry in this packet; its text is not appended
again as a separate prompt. Fixed instructions identify the trigger entry as
the request to answer and other entries as context. Messages arriving after
the snapshot belong to the next explicit invocation.

Room events are authoritative. Bind the previous native assistant response to
its accepted room event using task, generation, event ID, and exact-text digest.
When that reply appears in the next delta, send its provenance binding rather
than another copy of its text if already present in this native thread. Other
agents' replies and prior replies on a new thread are ordinary transcript entries.
Receipts record delivered event IDs, packet digest, and base/end revisions.
Advance the room cursor only in the transaction accepting the task's completed
result and assistant event. Result retries reuse this exact binding. Reconcile
the previous receipt and acknowledgement before starting another turn. A mismatch
never falls back to appending guessed history.

Validate the complete packet before turn submission. Limits apply to serialized
UTF-8 bytes and eligible entries. Over-limit context returns context_too_large;
never silently drop the oldest entries. Native compaction may summarize already
delivered turns, so full baseline delivery does not promise indefinite verbatim
recall. Application-level compaction or retrieval is separate future work.

Before resume and result acceptance, verify current requester authority, agent
admission, generation, and visibility-policy revision. A caller losing authorization or reaching its validated token expiry ends
that task's authority. Current room lifecycle has no durable membership or kick
operation; a future ACL must use the same policy-invalidation port. Removal of agent access, narrowing of transcript
visibility, or inability to verify previously disclosed sources invalidates the
room thread: abort its task and require a fresh baseline. Browser disconnection
or another human leaving does not itself erase still-authorized room history.
No stale native history is reused after an invalidating policy change.

## Proposed contract changes

The browser entry point is POST /api/agent-conversations/v1/turns,
as defined in the contracts profile. The UI does not also send chat.send. The resulting internal versioned task request carries
a conversation object: mode is new or continue; continuation requires its
platform ID and generation. Existing deterministic requests remain valid under
their existing entry points. The gateway derives requester identity from
authenticated claims.

Add an authenticated room-scoped query for the caller's active conversation,
so reload does not depend on browser storage or inferring session identity from chat.
Return platform conversation ID, shared room scope, generation, state, context
revision, and active task ID.
Also return runtime-confirmed model/effort and the latest telemetry snapshot
with its freshness status. Add an authenticated model-catalog query through the
worker, restricted by the deployment's model allowlist. Add explicit `model`
and `reasoningEffort` fields for Codex turns; validate the pair server-side
against the current runtime catalog. Existing agents do not accept these fields.
Carry the conversation and settings binding in the internal task packet, canonical hash,
worker invocation, normalized update, and persisted task result, together with
the context binding. Unknown agents, invalid mode combinations, cross-room IDs,
and unauthorized humans are rejected.

Define Codex success as a bounded result containing conversation ID and
assistant text. Optional citations must refer to disclosed inputs. Result
metadata includes confirmed model/effort and optional usage. Bind
settings and usage to the task's conversation generation; the mediator verifies
private runtime thread/turn IDs and forwards only normalized task-bound metadata.
Record safe settings/usage updates in profile task storage for authenticated
polling and replay; do not expose raw app-server messages to the browser. Model text
does not inherit the deterministic agent's exact-output guarantee. Preserve
existing retained room protocol semantics and compatibility fixtures. Contract
owners must approve the extension/release strategy in the profile before adding
methods, agent identities, or result discriminators; compatibility is not assumed
merely because fields are added.

## Headless app-server process and memory

Pin and verify the CLI version in the runtime image. Launch it with a process
API and argument vector, never a shell command assembled from chat text.
Use newline-delimited protocol messages over the subprocess's stdin/stdout.
The headless command is:

```text
codex app-server --listen stdio://
```

Initialize each connection with `initialize` and `initialized`. Create via
`thread/start`, resume by the stored exact ID via `thread/resume`, and submit
the prompt via `turn/start` with explicit `model` and `effort`. Set read-only
sandbox policy and `approvalPolicy: "never"` at thread creation/resume and on
each turn. Disable built-in shell/filesystem tools as well as external MCP,
plugins, hooks, and client tools in the verified initial deployment. Never bypass
sandboxing or execute model-requested client tools.
If the runtime requests an interactive approval, reject it or fail safely;
do not leave the turn waiting for an absent operator. Set an isolated working
directory and persistent worker-managed CODEX_HOME. Provision a minimal config
with no inherited operator MCP, hook, or plugin configuration. The runtime container exposes no
operator home, host repository, room database, or platform credentials.

Persist the returned `thread.id` from `thread/start` before submitting the first
turn, then bind the returned turn ID to its task receipt. Parse stdout as
bounded JSONL, correlate RPC replies by request ID and notifications by thread
and turn IDs, and consume only approved methods. Accumulate completed agentMessage
items, not reasoning/tool items or unfinished deltas. Prefer phase final_answer;
join multiple final items in their observed order with a newline. If the pinned
runtime omits phase, use its last completed agentMessage item only after matching
turn completion; never use a message explicitly labelled commentary as final.
The fake protocol fixtures and live smoke test must verify this fallback for the
pinned version. A successful reply requires
a matching `turn/completed` with status `completed` and a nonempty final
assistant message. A successful turn does not itself cause app-server to exit;
after durable result reconciliation, the worker closes and reaps the now-idle
process as specified in the profile. Failed/interrupted turns, protocol errors,
unexpected process exit during a turn, or missing completion fail the task.
Drain bounded stderr for diagnostics;
do not publish raw stderr, reasoning, tool output, or credentials into chat.

Resume the exact thread in the same persistent store. Codex restores previous
turns and receives the validated room delta; no memory service reconstructs its
native history. A new conversation receives fixed instructions and the complete
authorized room baseline, including prior public Codex replies as room sources.
Never import an archived native thread. Authorization and policy checks follow
the room-history rules above.

## Model and reasoning-effort controls

Fetch all pages of `model/list` using the service's configured provider. Expose
picker-visible entries allowed by platform policy, their display names,
`defaultReasoningEffort`, and `supportedReasoningEfforts`. Treat this as a
catalog rather than proof of account entitlement. Refresh after worker restart
and reject removed/unsupported selections without fallback inference.

The UI displays resolved default selections before the first prompt. Changing
the model retains the selected effort only when supported by the new model;
otherwise display its catalog default and require acknowledgement before
submission. Controls are disabled while a task is queued or running. The human
may change both settings between turns without creating a new conversation.
Include the explicit pair in the next task fingerprint and invocation.

Confirm effective settings from thread/start or thread/resume responses and
the active-turn metadata exposed by the pinned protocol. Do not present a
browser selection as runtime-confirmed. Persist accepted defaults for future
turns and settings used for each reply. Where the runtime reports a model
reroute, show the reported model for that turn separately from the selected
default. If confirmation is missing, label the setting unconfirmed. The adapter
must specify the pinned schema's thread start/resume model and reasoningEffort
fields, thread/settings/updated correlation, and turn-bound model/rerouted
handling in its implementation plan. A settings notification without a turn ID
is correlated only within the single reserved turn on that dedicated process;
it is not proof of a model request's actual routing. A null effort remains
unconfirmed.

## Context-window indicator

Consume `thread/tokenUsage/updated` only for the active task's thread/turn and
generation. The local 0.160.0 generated schema contains `tokenUsage.last`,
`tokenUsage.total`, and nullable `tokenUsage.modelContextWindow`. Keep aggregate
`total` counters separate from window occupancy.

When the last report is valid and the window is positive, calculate an estimate
as `100 * tokenUsage.last.totalTokens / modelContextWindow`. Label it **Estimated
context used (last request)**; this is a runtime usage-based estimate, not an
exact count of the next prompt. Cached/reasoning token fields are breakdowns
and are not added again. Show the reported token count/window, timestamp,
and stale status in a tooltip. Bound the visual meter to 0–100%; if the raw
estimate exceeds 100%, preserve that information in its text rather than
silently presenting it as an ordinary 100% report.

New conversations start with no reading. On a model change, invalidate the old
denominator until a new bound report arrives. Compaction invalidates old usage
until a fresh report is available, so usage may decrease. On resume, saved
telemetry is labelled last reported rather than live unless refreshed. Missing
or invalid fields produce **Context usage unavailable**, not an invented zero
or a ratio based on advertised model limits or cumulative billing tokens.

Verify these field semantics with the pinned runtime during integration; the
schema establishes available fields, not exact next-turn occupancy. If the
runtime cannot supply a reliable numerator/window pair, retain the unavailable
state and ship model/effort controls independently.

## Timeouts and recovery

Use a Codex-specific configurable turn deadline, initially 180 seconds, inside
the existing five-minute lease with a submission margin. The Reference Agent
retains its ten-second execution budget. Limit concurrent workers, JSONL line
size, total output, and final reply size using explicit validated configuration.
Interrupt the bound turn on deadline, lost authorization, or lost lease. If
interruption is not acknowledged promptly, terminate and reap its dedicated
subprocess tree. Terminate and reap on worker shutdown. Do not allow terminating
one user's turn to disrupt another: each live conversation uses a separate
app-server process, bounded by a configurable worker concurrency limit. Late
results cannot mutate the room or conversation.

Persist a task receipt as reserved before launching, then running with thread
binding, then completed with normalized output. A recovered completed receipt
can replay its result without another CLI invocation. A recovered uncertain
running receipt must fail with `conversation_interrupted`, mark the conversation
unusable, and require a fresh session. The
[profile's state and crash rules](conversation-integration-profile.md) specify
write ordering, first-turn failure, and replacement behavior. Do not promise
exactly-once provider execution across process/database crashes. Prevent broker lease reclamation
from blindly reinvoking an uncertain task.

Mark a failed turn's conversation unusable when the worker cannot establish
whether its history was modified. A lost result acknowledgement retries only
the already recorded result. Failure codes distinguish runtime unavailable,
authentication required, session unavailable, busy, timeout, and interrupted;
messages remain safe for room display.

## Platform

Provide an opt-in local Codex service with dedicated persistent session storage.
Supply service-owned provider authentication from local secret configuration.
Use an API-key authentication path for the initial automated deployment;
personal ChatGPT session import is outside scope. The UI advertises Codex only
when its configured capability is enabled.

Give this runtime separately reviewed provider egress through a dedicated
restricted HTTPS proxy. Initially api.openai.com is the sole provider HTTPS
origin; arbitrary redirects and destinations are rejected.
Keep existing reference-agent network restrictions in place. A read-only
filesystem alone is insufficient to restrict network access. Review credential
injection and session-volume permissions before enabling the live service.

## Repository work

- Contracts: versioned agent integration profile, admitted capability shape,
  conversation/model queries, turn settings/usage, result schemas, and
  compatibility fixtures.
- Room gateway: conversation migration/store, authorization and idempotency,
  task reservation, agent-aware claiming, internal binding, and recovery.
- Agent gateway: pinned agent admission, authenticated capability queries,
  agent-aware dispatch, normalized result validation, and scoped invocation.
- New Codex agent repository: A2A worker, app-server adapter, model/effort
  discovery, usage normalization, native session storage, persistent receipts,
  runtime image, independent specifications, and tests.
- Workspace UI: explicit Codex target, fresh/continue controls, active-session
  restoration, model/effort selectors, confirmed settings, context indicator,
  busy state, and final assistant reply in the chat stream.
- Platform: opt-in service/image, secrets, persistent storage, restricted egress,
  configuration, and integration smoke test.

Before implementation, mirror approved scope into the affected child
specifications and record the owning issue for contribution traceability.
The approved repository foundation registers this independent child in the root
workspace. The coordinated child specifications and written plan were approved on
2026-10-05 with accepted issue traceability. Published contract compatibility,
dependency order and runtime admission/isolation remain execution gates.

## Future directory guidance

The initial process uses an isolated working directory containing only fixed
instructions, separate from CODEX_HOME and its persistent session store.
No client-supplied path is accepted. Preserve a worker-owned guidance identity
in the internal conversation binding: initially the fixed instruction revision.
Future immutable specification and curated-memory bundles can replace that
identity only through reviewed configuration and a new native thread. See
[guided workspace requirements](../what/guided-workspace.md). This extension does
not add host mounts, memory writes, or extra tools to the initial release.

## Verification

Use a fake app-server executable to verify startup/handshake, exact-ID resume,
captured thread/turn bindings, malformed/oversized JSONL, failure events,
timeout/process cleanup, session loss, completed-receipt replay, and uncertain
restart recovery.
Gateway integration tests verify existing room participation permissions, fresh
generations, duplicate requests, simultaneous turns, stale leases, token expiry,
and agent/disclosure-policy revocation. Future membership controls use the same
authorization port; browser Leave remains disconnection, not revocation.
History fixtures verify first invocation after multi-human discussion, another
human continuing the thread, intervening ordinary messages, hidden sequence
gaps, excluded targeted messages, single trigger inclusion, accepted native-reply
binding, policy invalidation, wrong base/digest, context limits, and reset with a
new baseline. Trigger tests prove aliases, quoted mentions, and agent replies
do not invoke Codex.
Adapter tests verify catalog pagination, model-specific efforts, confirmed
settings, setting changes on the same thread, and model-access errors without
fallback. Usage tests cover last versus cumulative counts, missing/zero windows,
cached/reasoning breakdowns without double counting, over-capacity readings,
out-of-order/wrong-thread updates, fresh-session reset, model switches,
compaction, and stale restoration. UI tests verify start/continue/new controls,
model/effort selectors, unsupported effort acknowledgement, visible settings,
meter/unavailable states, and restoration after reload.
Run existing contract, gateway, UI, and platform regression gates.
Verify capability negotiation with a non-Codex fixture that supports
conversation turns but omits model, effort, and usage controls. Build the Codex
agent independently against a pinned contract revision, and verify the gateway
can invoke its reviewed image without linking its runtime implementation.

An opt-in live smoke test sends a unique fact, asks for that fact on a resumed
turn, restarts the worker and repeats, then starts fresh and verifies a distinct
thread and a fresh authorized room baseline without importing the old native
thread. Verify freshness structurally: old public facts can legitimately be
available from room history, so a model's answer cannot prove thread freshness.
Begin the smoke test with a unique fact in an ordinary human room message,
then have a different human address Codex about it. Continue after additional
ordinary discussion and verify the delivered delta structurally.
Change model and effort
between turns and verify preserved thread identity, restored history, runtime
confirmation, and telemetry from that turn. A second model is exercised only
when accessible to the configured account; record coverage explicitly. Live verification needs
configured provider authentication and restricted egress; do not claim it has
passed based on fake app-server tests.

## Task 4 adapter execution decomposition

Task 4 is authorized after the verified gateway route checkpoint. The independent
library consumes the published conversation release and the stable generated
Codex CLI 0.160.0 protocol. `contracts/codex-app-server-0.160.0/lock.json` hashes
its unmodified generated v2 schema and initialize response. Schema generation
uses an isolated temporary home and does not start inference.

The host config supplies an executable and argument vector, an isolated cwd and
native home, a deployment model-ID allowlist, catalog/guidance revisions and
bounds that may only lower the approved maxima. The child receives a cleared
environment with worker-owned HOME/CODEX_HOME and fixed nonsecret defaults.
Provider-key/proxy injection, authenticated transport and durable receipt
implementation belong to Task 5/8, not this provider-free library unit.

Validate the complete packet and native mapping before creating/resuming a
thread. Catalog model IDs are opaque options mapping to the native `model`
field. Effort IDs are generated from each native catalog effort and mapped
inside the adapter; callers cannot pass a native enum directly. Discover every
catalog page, reject duplicates/cycles or unsupported choices, and never use a
hidden or disallowed model. Refresh catalog for each new process.

An async host barrier receives the exact thread ID after creation/resume and
before turn/start. Task 5 must commit mapping/submission intent there. Barrier
failure prevents submission and reaps the process. The library does not claim
durable or exactly-once execution independently. One execute operation per
process avoids unacknowledged history reuse; the host closes successful idle
processes after result reconciliation. Error, timeout, cancellation and Drop
terminate the dedicated process group; explicit close awaits child reaping.

JSONL stdout and stderr are bounded independently and collectively. Parse
unique object keys, correlate replies by RPC ID, reject server requests for
approval/client tools, and reject activity from another thread/turn. Select
completed agentMessage items only after matching completed turn status; prefer
all final_answer items in observation order, or the last phase-less completed
item when no explicit final exists. Commentary and unfinished deltas cannot
produce success. Generated native schemas constrain consumed event structures;
the closed published profile constrains normalized packets and replies.

Thread start/resume use `config.model_reasoning_effort`; each turn also uses the
native effort field. Settings map runtime model/effort confirmation to public
options. Thread-only settings notifications describe configured settings only
within the dedicated active turn; turn-bound model reroutes remain separately
reported and grant no selection authority. Usage binds the exact thread/turn,
uses last.totalTokens without adding breakdowns, and never invents a denominator.
Missing/invalid reports remain unavailable; model switches/reset/compaction
invalidate earlier readings. Tests verify process requests and lifecycle but do
not prove live tool or network isolation.

## Task 4 provider-free verification checkpoint — 2026-10-05

The maintainer authorized this adapter unit after Task 3. The isolated branch
`codex-app-server-adapter` consumes the actual published profile and unmodified
stable CLI 0.160.0 schemas. The root coordinated plan records the exact local
commit. Source, tests, generated-schema provenance and dependency/license
evidence belong to this independent repository; no gateway code was copied.

The final provider-free suite has 21 passing tests: 15 external-process tests,
five catalog/usage tests and one close-cancellation regression. Reproducing
regressions addressed review findings for execution cancellation, generation
binding, model-change telemetry and cancelled close. Final independent review
has no remaining Critical or Important findings. Formatting, Clippy with
warnings denied, 139 vendored-file hashes, documentation and root governance
checks pass. Rust 1.93.1 was exercised; the declared 1.85 minimum was not directly
exercised. See docs/dependency-evidence.json for the inactive WASI dependency.

The test executable is synthetic and makes no inference calls. Explicit
no-tool/read-only/never-approve requests are verified at the process boundary;
no live isolation, end-to-end interoperability or production readiness is
claimed. Task 5 owns durable receipts, authenticated worker transport and
packaging. Provider access, publication and activation remain separate gates.

Task 4 source revision `e61a5f79568ce24e411f559efc5290000638395a` is included in
the local main integration, merged from `codex-app-server-adapter`.

## Task 5 worker execution checkpoint — 2026-10-06

The authorized worker unit adds SQLite mapping/receipts and broker acknowledgements,
four process slots, scoped concurrency, authenticated A2A/card/control transport,
expiry/cancellation and independent pinned packaging. Its synthetic subprocess
and real-SQLite suite has 37 passing tests: the 21 adapter tests plus 12 receipt
and four HTTP tests. The root plan records the exact isolated local commit and
image identity. Rust/Cargo 1.93.1 was exercised; the declared 1.85 minimum was not.

Review regressions reproduced and fixed cancellation during a blocked completion
write, native replies duplicated as transcript text, missing native bindings and
policy rollback. Missing expected bindings and invalidating policy changes
persist invalidation and require explicit new. A terminal mutex is acquired after
SQLite writes and immediately before the final authority check/commit; cancellation
can win while persistence waits, and completion wins once final commit begins.
Processes can close after durable completion while broker acknowledgement is
pending; native history remains private and continuation stays blocked.

The admitted A2A server handler interface/native types are reused with an Axum
JSON-RPC wrapper that preserves canonical integer types. The stock protobuf
router coerces integers into floats and is unsuitable for exact profile packets.
This is a transport implementation detail, not a cross-repository contract change.

Formatting, Clippy, exact 139 profile/native files, 477 retained legal texts for
275 locked crates, documentation and root governance checks pass. Independent
review has no remaining Critical or Important findings. ARM64 image build and
network-disabled/read-only package check verify the pinned Codex release, schema
and UID/GID 10003; unconfigured service startup is rejected. x86_64 CI is defined
but has not been executed locally. No provider inference, deployment activation,
merge or publication occurred; Tasks 6–9 own the remaining integration gates.

Task 5 source revision `b23cf7cd002270de16a7b572a0e810e2fd9ff15d` is included
in the local main integration, merged from `codex-worker-receipts`.

## Completed-result replacement clarification (2026-10-07)

A completed receipt can remain pending broker acknowledgement after the broker
terminally rejects that task. Cancellation of a completed task preserves its
receipt, as required by the published profile. A subsequently authenticated
explicit New baseline may replace the room/agent mapping only with a different
conversation ID and strictly greater generation. Reserved/running tasks remain
exclusive. Continuation of pending acknowledgement stays blocked. Replacement
clears the native mapping and starts a distinct thread; completed receipts and
conflicting-ack checks remain intact. A late old acknowledgement can update
only its old receipt, never ready the newer conversation. Task/get and receipt
projection retain the old completed result; stale execution cannot reopen it.

## Task 6 approved-profile transport correction — 2026-10-06

The approved contracts profile requires a closed A2A input DataPart envelope
`{profileVersion, packet: TaskInput}` and completed artifact
`{reply: InternalReply, runtimeBinding: {threadId, turnId}}`. Matching task/context
IDs derive from the inner packet. Bare packets, extra envelope fields and wrong
profiles fail before inference. Worker.execute continues to return InternalReply.
The authenticated receipt projection adds runtimeBinding from committed native
thread/turn columns only for completed receipts, otherwise null. GetTask and
CancelTask replay the same bound completed artifact. The mediator compares this
private binding with its durable worker receipt; only InternalReply reaches the
broker/browser. Native identifiers are worker/mediator-private; no native session
files or credentials are returned. Provider-key echoes in identifiers are rejected
before persisting those identifiers. This corrects Task 5 transport implementation
to the already approved profile without adding routes or provider activation.

The corrected transport source is committed locally at
`6a0c03548053d6ad21958a1c2f8c442ae777d35c` on
`codex-worker-transport-contract`. Independent read-only review found no blockers;
38 existing tests and six service tests in an independent regression copy pass.
The rebuilt ARM64 image is
`sha256:c3951b12e58154f289c6554fe27768c315001c48b1dfdec13791423736966eae`.
Its pinned CLI/archive/schema checks and network-none/read-only package check
pass. Unconfigured startup exits 1 before inference. Original Task 5 source and
image remain historical checkpoints; no provider use, activation or publication
was performed. Detailed package evidence is in `docs/image-evidence.json` in the isolated
`codex-worker-transport-contract` checkout.

Task 6 profile review also enforces `expiresAt <= leaseExpiresAt`, alongside the
authorization deadline and 180-second packet bound, before any app-server protocol
request. A still-live lease ending before the packet deadline is invalid input;
equality remains accepted. This implements the approved published wire annex.

The final lease-guard source is `9dfc90189526bdc63bd1be8c189da2b665f3387f`.
Independent scoped review and all 39 provider-free tests pass. The final rebuilt
ARM64 image is
`sha256:95145520f4249ac1e843c0f13a817e0c42cfc578735abef5fa7b760333596a1b`,
superseding the earlier Task 6 transport image above. Archive/version/both schema
checks and network-none/read-only package verification pass; unconfigured startup
exits 1 before inference. Detailed evidence preserves both earlier image identities.
No provider use, service activation or publication occurred.

## Task 8 local packaging checkpoint — 2026-10-07

Platform `9626bc46f8b74c2a58b2578c4f744996f3d41317` on `codex-opt-in-platform` and worker `d40e4a8cd5efc77c7161742aec7ade289efb357a` on
`codex-worker-tool-policy` passed independent task review. The coordinated plan
records immutable image identities and synthetic kernel/TLS/startup/native-tool
capture evidence. Feature flags alone were insufficient for initial tool
restriction; the corrected pinned worker binds sanitized catalog, controls and
actual CLI evidence. Linux ARM64 is verified locally; x86_64 remains blocked on
equivalent capture. Cold bootstrap admission expires within five seconds after
health renewal stops; no instantaneous withdrawal from already-open UI is claimed.
The Task 8 worker correction is included in the local main integration. The
platform packaging branch and other component checkouts remain separate. No
provider inference, activation, publication or live verification is claimed.

## Task 8 tool-policy correction (2026-10-07)

The approved initial no-tools requirement needs both feature controls and pinned
model metadata. Codex0.160.0 selects apply_patch and other handlers from model
metadata independently of some feature flags. The Task6 version-only package is
therefore insufficient for deployment admission.

The worker now vendors the exact bundled model catalog from upstream tree
`a956835d020762cb2b570053af06f643a11c0ecc`, retaining all non-tool fields. It changes
only shell_type, apply_patch_tool_type, experimental_supported_tools, tool_mode,
supports_search_tool and multi_agent_version. Startup uses an immutable, hashed
restricted catalog and explicit controls for tools, agents, extensions and
external discovery. A static catalog prevents unsanitized refresh/merge. Native
`model/list` still supplies public IDs/efforts; execution intersects that native
catalog with deployment admission and the exact reviewed metadata/capture cases.
Unknown, prefixed/namespaced or unreviewed models/efforts fail closed. Known
admitted model changes retain the existing effective-settings semantics.

[Actual native request evidence](../../../contracts/codex-app-server-0.160.0/tool-policy-proof-aarch64.json)
binds the Linuxaarch64 CLI binary, catalog and controls to44 completed synthetic
model/effort cases across eight visible models, plus a fresh-process resume.
All nested provider tool arrays were empty. This is a loopback capture under
`--network none`, with no provider credential or inference. Native Ultra settings
remain Ultra; the pinned CLI resolves their wire effort through the preserved
model metadata (valid override, then max, then last non-Ultra, then medium).
The test records both values. No account model access is established.

`--verify-package` validates version/UID, installed catalog/controls/proof bytes,
and the actual CLI binary digest before printing the required empty-tool marker.
The runtime service checks the same package binding before opening its endpoint.
Linuxx86_64 has no captured binary evidence in this change and fails package
admission until an equivalent reviewed capture is added. No architecture coverage
is inferred from the archive pin or source inspection.

The reproducible [capture harness](../../../scripts/test-native-tool-policy.py),
[policy checker](../../../scripts/check_tool_policy.py) and
[provenance](../../../contracts/codex-app-server-0.160.0/TOOL_POLICY.md)
record this narrow correction. The production provider origin remains fixed.

The actual native harness also injected six unsolicited function calls: apply_patch,
exec_command, shell, exec, client_tool and an MCP canary. Each produced a native
unknown/unsupported tool result tied to its call ID and tool name; no client tool
request or filesystem canary occurred. Worker protocol regression tests separately
reject forbidden tool/approval events. This is representative negative handler
coverage, not a claim that every possible hostile native event was enumerated.

## Task 9 synthetic verification and correction checkpoint — 2026-10-07

The later defaults-discovery amendment and candidate checkpoint supersede this pre-amendment F1/default-discovery disposition only; Task 9 remains open for remaining gates.


Provider-free checkpoint only; Task 9 and the milestone remain open.

Task-scoped verification review: Approved. Broad implementation review: Partial
spec compliance; quality Needs follow-up. B1–B3 (pending-ack recovery, omitted
shared settings and receipt-correlated safe failures) are addressed. B4 is
partial: explicit initial/reset selection works for full-capability admission,
but automatic server-default display requires an approved interface amendment.
F1: unresolved Important reasoning-only UI deadlock. Optional capabilities are
independent; an effort-only admission cannot establish the guard-required model
through its hidden selector. This prevents initial/reset invocation and blocks
whole-milestone/merge readiness. No second broad fix wave or waiver is implied.

| Owner | Final reviewed local revision |
|---|---|
| contracts | `85baf86e574276fcd036e53e23641af6aad602f9` |
| broker | `fd05cb48b8508e7939f9cdf9df275742a06fc4f8` |
| mediator | `6c3d96b4763871b9addc9bc7223e71ee7d38abd9` |
| worker | `b0d43ec2b5b0c8da035d4ccff754545132b978d4` |
| ui | `e51d67e9e1a986601df6b5e1acf68aaf7ae0870d` |
| platform | `637a69279f0fe5019560b1e54d28f48c1c715897` |

All six reviewed worktrees were clean when this checkpoint was prepared.
Runtime is committed only on isolated local branches; originals retain their
runtime/scaffold and unrelated edits. Contracts v1.0.0 and dependency lockfiles
remain unchanged.

Controller final verification on platform revision above: `node
scripts/smoke-codex-conversation.mjs --fake` (session85023) exit0, six original
crash/commit boundaries, 11 fake native turns, exact baseline/delta/source IDs,
targeted/cross-room exclusion, duplicate=one logical turn, worker restart and
fresh reset, shared omitted settings, rejected-completion recovery and exact
execution_failed/session_unavailable/runtime_unavailable projections. `node
--test scripts/tests/codex-conversation-smoke.test.mjs` (session23304) exit0,
13 passed, zero failed. This is synthetic native/identity/private-DNS adapter
coverage, not whole packaged Compose, real Keycloak/browser or provider proof.

Inspected owner logs and independent review record broker150 passed + one
pre-existing ignored live test; mediator65 passed, zero failed/ignored (correcting
the earlier reported68); worker46; UI121 + pin/tamper checks and production
build. Owner fixture tests3, actual assertion-failure/SIGTERM/SIGINT cleanup3,
package/startup checks10 passed. Earlier contracts/regression/legal/pin evidence
is retained with original attribution, not presented as rerun here.

New ARM64 worker image:
`sha256:2d8bfade27802f910cf68e832722c93b4a2acc2addb825711e1223617a4cd385`.
Compiled runtime revision `b418a76e0e7ca047b5fe995eb17519aced369a06`; worker
head above adds evidence documentation. Immutable image readiness checks used
network-none/read-only/cap-drop-all, both admission markers; default invocation
refused as expected. Actual native 44-setting/eight-model/resume/six unsolicited
tool refusal evidence remains attributed to its earlier source/image, not this
new image. CLI/catalog/control hashes are unchanged. x86_64 native admission and
Rust1.85 minimum-version checks remain unrun.

Default discovery: pending specification approval. The local proposed How is
`thought-khoral-codex-agent/.ai/specs/how/default-settings-discovery-proposal.md`.
It proposes a read-only authenticated defaults query in a new immutable v1.1.0
artifact and independent mixed-capability controls, covering absent conversation
and explicit New/reset. It authorizes no runtime or published contract changes.
Live provider verification: pending. Account/model availability, actual native
history, live tool/egress/key isolation, packaged deployment/private DNS and real
browser/identity evidence remain separately gated. No merge, push, publication,
service activation or provider inference occurred.

Independent review artifacts are retained outside Git at
`/private/tmp/codex-conversation-task9/final-fix-review.md`,
`final-implementation-review.md`, and `task9-fix-review.md`; owner evidence at
`/private/tmp/Task9-final-fix-evidence/`. Final root/documentation/source-reference
and identity gate results will be recorded in the controller checkpoint after
these source-derived record updates. The aggregate release checklist remains
unchecked; passing synthetic checks do not resolve F1 or default discovery.

## Approved defaults-discovery amendment — 2026-10-07

The maintainer approved the [visible server defaults design](https://github.com/thoughtkhoral/thought-khoral-codex-agent/blob/main/.ai/specs/how/default-settings-discovery-proposal.md) in
this conversation on 2026-10-07 after an explicit specification approval request.
It authorizes coordinated local implementation and synthetic verification of
the additive authenticated defaults query and independently optional model/effort
controls, including the F1 initial/reset effort-only deadlock. The accepted
design is the governing amendment to earlier default-visibility wording.

The contracts owner defines `ResolvedSettingsView` at
`GET /api/agent-conversations/v1/rooms/{roomId}/agents/{agentId}/defaults` in
new immutable artifact `thought-khoral-agent-conversation-v1.1.0`, retaining the
v1 profile/namespace and all existing published v1.0 schema/fixture bytes.
The broker validates authenticated room/agent authority, current admission,
catalog revision, policy-default pair and five-second bound before responding.
The read has no task/event/conversation/lease/native-state mutation, exposes no
effective-settings confirmation, credentials or private/native identifiers,
uses the existing safe ProfileError/HTTP mapping and `Cache-Control: no-store`.
There is no inferred catalog-order model or inference fallback.

The UI resolves and displays the concrete explicit next-turn pair when absent
or explicitly New/reset; restored continuation uses accepted shared settings.
Both capabilities allow both controls; effort-only keeps the resolved model
read-only; model-only keeps the displayed model-specific catalog default effort
read-only; neither capability retains the settings-free path. Unsupported
controls stay uneditable and no hidden control blocks a valid required choice.
Catalog/pair mismatch requires bounded refresh or an explicit unavailable state.
A still-valid explicit pair is not replaced after a deployment-default-only change.

As a scoped exception to the earlier published-artifact-first execution order,
isolated consumers may pin a reproducible local candidate from an exact committed
contracts revision, verified archive and per-file SHA-256 values, clearly marked
unreleased. This exception is only for this amendment's local pre-publication
development and synthetic testing. Published v1.0 provenance/bytes remain intact.
The later local merges do not authorize release publication, shipped
interoperability, push, provider use or service activation. Whole
milestone/Task9 acceptance remains open.

## Defaults discovery local synthetic checkpoint — 2026-10-07

All four defaults-amendment tasks passed their independent reviews. The final
whole-branch review passed. The amendment's correction for F1 (the initial/New reasoning-only settings
deadlock) and visible defaults discovery are accepted for this local synthetic
candidate.

| Source | Exact local revision | Retained worktree |
| --- | --- | --- |
| contracts | `1ea828f28725ddaaefa21d083473f9abbd777975` | `/private/tmp/codex-conversation-defaults/contracts` |
| broker | `2e7d23b467c572819f498c3b9bf14d74a62dc821` | `/private/tmp/codex-conversation-defaults/room-gateway` |
| mediator | `6c3d96b4763871b9addc9bc7223e71ee7d38abd9` | `/private/tmp/codex-conversation-final-fix/agent-gateway` |
| worker | `b0d43ec2b5b0c8da035d4ccff754545132b978d4` | `/private/tmp/codex-conversation-final-fix/worker` |
| ui | `79e5e7310a450efea561548cd87871446c1939aa` | `/private/tmp/codex-conversation-defaults/workspace-ui` |
| platform | `2d856773078a7caa542d719e539b55a5ab2dafaa` | `/private/tmp/codex-conversation-defaults/platform` |

The composed run was executed at `f9afeb20b746200daa9cdef0406c03f88a422b68`.
The subsequent path-provenance correction was tested and scoped-reviewed at
`220f6e0c74a29c000d7de81c0cb77823de0bd15c`;
the final platform revision above adds completion metadata only. This Codex
agent repository separately merges its reviewed provider-free adapter/worker
history into local main; other component repositories remain on their own branches.

The unreleased candidate contract source is
`1ea828f28725ddaaefa21d083473f9abbd777975`, proposed release
`thought-khoral-agent-conversation-v1.1.0`. Its archive SHA-256 is
`fab59a486f6498b843467202debcb0768403bd57ba7dda41be2a01e5f23fdda8`
and externally anchored lock SHA-256 is
`7914d32eae2487879a68405b5095a6b9aa91355f87529c43f4055844821902a9`.
All 156 candidate payload files match in broker/UI; published v1.0 bytes remain
unchanged. The profile and API namespace stay v1. This is not a published release.

Evidence: retained 125 contract fixtures plus 16 additive cases and 6 candidate
integrity tests; broker serial suite 158 passed with 1 existing live-only test
ignored; UI full suite 190 passed with 1 intentional composed skip, followed by
scoped harness/TypeScript checks; 26 source-pin and 13 retained runner guards;
5 fixture unit tests; 3 actual failure/SIGTERM/SIGINT cleanup cases. The composed
candidate passed 12 capability/lifecycle cases, 3 display/send mutation cases,
15 actual HTTP UI children with 90 test passes, and 24 synthetic native turns
(11 retained baseline plus 13 added). Stale/removed pairs allocate no task/event
or native turn, retain the prompt and require explicit Refresh. Default-only
changes preserve the displayed explicit pair; unavailable replay is immutable.
Paused-publisher regressions verified RED before and GREEN after atomic exclusive
handshake publication. Owned processes, containers and staging files were cleaned.

The current composed state is `/var/folders/70/5kxy5kys3bj0252chp3ck8900000gn/T/Task9-codex-conversation-j9py6w`. Full provenance,
task/thread bindings, raw log references, limitations and review reports remain in
`/private/tmp/codex-conversation-defaults/defaults-reviewed-checkpoint.json` and
`/private/tmp/codex-conversation-defaults/task-4-logs/`. Root hierarchy/reference/
identity, scaffold documentation and whitespace results are recorded separately
in `/private/tmp/codex-conversation-defaults/final-gates.json` after synchronization.
The old parallel broker fixture port collision and Vite chunk advisory are
retained limitations; no passing parallel broker-suite claim is made.

Publication: pending

Packaged-stack verification: pending

Live provider verification: pending

The composed gate uses jsdom, a synthetic room socket, actual conversation HTTP
and storage, and a fake native executable. It does not establish packaged Compose,
real browser/Keycloak, provider, architecture-minimum or new-image acceptance.
Task 9 and milestone aggregate gates remain open. Specification/memory-guided
working directories remain the separately scoped future extension.


## Local main integration checkpoint — 2026-10-07

The user first authorized merging the reviewed provider-free adapter and worker
history into this repository's local `main`. On 2026-10-07 the user also
authorized local merges of the reviewed contracts, broker, mediator, UI and
platform candidates into their owning repositories' `main` branches. The exact
source commits, merge commits, and verification are recorded in the
[coordinated plan](https://github.com/thoughtkhoral/thought-khoral/blob/main/.ai/specs/how/codex-room-conversations-implementation-plan.md).
These local commits have not been pushed. The v1.1 contract remains unreleased;
packaged-stack, provider, activation and publication gates remain open.

## Pushed POC checkpoint — 2026-10-07

The provider-free adapter/worker and reviewed room-integration commits are pushed
to their owning GitHub `main` branches. This repository's current pushed
integration checkpoint is `c2c0660948673b573de753ed66fa6a1fadda24e7`; exact
component commits are in the [coordinated plan](https://github.com/thoughtkhoral/thought-khoral/blob/main/.ai/specs/how/codex-room-conversations-implementation-plan.md).
The v1.1 contract release/tag does not exist. Provider-free and synthetic
verification passed as recorded above; packaged-stack and separately authorized
live verification remain open. No production-readiness claim is made.

## Architecture evidence amendment — 2026-11-19

The maintainer approved the [bounded package amendment](x86-package-evidence-proposal.md)
in this working session. The worker adds independently captured x86_64 proof,
selects its embedded and installed evidence by build target architecture, and
retains exact CLI/catalog/control/proof verification. Both evidence files are
packaged; another architecture's evidence cannot satisfy the selected binding.
Unsupported architectures are rejected at build time. The capture harness
requires immutable CLI-source and Python-harness image IDs of the requested
platform. The existing default ARM64 source-image pin is retained.

The x86_64 proof was captured from the actual pinned binary under CPU emulation
in an isolated Linux ARM64 VM: 44 model/effort cases, fresh-process resume, and
six unsolicited-tool refusals, with no provider inference. This does not establish
native x86_64 CI, packaged-stack, or live-provider acceptance. Those gates and
the declared Rust 1.85 minimum remain independently verified requirements.

The initial capture used image
`sha256:343da50d46e7e77568a6fb99172c46f4f319a92acabe943e90e37b8dba7ea3ae`,
built from retained worker image
`sha256:2d8bfade27802f910cf68e832722c93b4a2acc2addb825711e1223617a4cd385`
and Python/proxy harness image
`sha256:5f7a8ad30098b2df613293631bf1695281b387868cefdafb5a82c3e1f3b4c326`,
with its Codex executable replaced by the checksum-verified x86_64 release.
The release archive SHA-256 is
`306865417d4ee7a927785852910a527f41e1e159add390ac5ae3accb67d44a13`;
the installed executable SHA-256 is
`12eb3e81114588aca3b7998f4f19e8997b056aca08e57a7ca7c8a3ec8c652aad`.
The unchanged `--inside` capture from source `fd1a34d82973deb8e73031f1f57750ad2607173a`
ran under ARM64 Python, with only the x86_64 executable emulated. From the worker
checkout, the equivalent isolated invocation is:

```sh
podman run --rm --network none --cap-drop ALL --read-only --tmpfs /tmp \
  -v "$PWD:/proof:ro" -v /private/tmp/thought-khoral-resume-2026-11-19/x86-capture/result:/result \
  --entrypoint python3 \
  sha256:343da50d46e7e77568a6fb99172c46f4f319a92acabe943e90e37b8dba7ea3ae \
  /proof/scripts/test-native-tool-policy.py --inside /result/tool-policy-proof-x86_64.json
```

The output proof SHA-256 is
`db8557b9f852583002397827c28e8f76078f02d4aabbfad2aecfe6617ab20c58`.
This initial mixed-architecture capture is separate from the new harness CLI,
which requires both supplied images to match its explicit target platform.

## Rust 1.85 lock correction — 2026-11-19

The maintainer approved the [bounded compatibility correction](rust-185-lock-compatibility-proposal.md)
after the actual minimum compiler rejected locked `yoke-derive 0.8.3`.
The worker now pins `yoke-derive 0.8.2`, preserving `yoke 0.8.3` and adding
the derive crate's required `synstructure 0.13.2` alongside the existing 0.14.0.
Direct dependency requirements and the declared Rust 1.85 floor are unchanged.
The exact approved lock SHA-256 is
`1c70ff10992b000c93232155ca0032cab9b7a6c27a13ca4ac46eba862e864a34`.

The dependency inventory covers all 276 registry packages and checksums in that
lock, with 478 retained legal files. Replacement and added legal texts were
extracted from checksum-verified crate archives. Final-source host verification
is recorded in the amendment; Linux minimum-version and image verification
remain separately attributed. Earlier Linux images were built from the prior
lock. No service activation, protocol, tool policy, or provider access changes
are included.

## Approved native Linux acceptance — 2026-11-19

The maintainer approved the [focused Linux acceptance How](linux-worker-acceptance.md)
before CI/helper implementation. It extends existing build/portability verification,
preserves the product What and runtime boundaries, and keeps all native acceptance
claims open until real jobs pass. Publication and CI were subsequently authorized;
all six native Linux jobs passed at `9bcdbde`, with reviewed source/lock, exact
CLI proof and cleanup evidence retained in that How. Local service activation,
Task 9, browser/live and release acceptance remain separate.


## Approved Task 9 native startup compatibility — 2026-11-23

The maintainer approved the bounded [root correction proposal](https://github.com/thoughtkhoral/thought-khoral/blob/main/.ai/specs/how/task9-runtime-compatibility-proposal-2026-11-23.md)
on 2026-11-23; its [execution record](https://github.com/thoughtkhoral/thought-khoral/blob/main/.ai/specs/how/task9-integration-2026-11-23.md)
retains the activation failure. This authorizes local implementation and
provider-free verification, with no What or public-contract expansion.

Native CLI 0.160.0 server notifications may contain optional `emittedAtMs` as
pinned in `ServerNotification`: a bounded signed 64-bit JSON integer, never a
string, fraction, null or metadata on a response/client request. Keep envelopes
closed to other keys and retain all existing byte/depth/output limits. This
metadata has no room-order, context-authority, settings or receipt semantics.

Both catalog discovery and conversation processing must validate and explicitly
dispose of `configWarning` and `remoteControl/status/changed` using their pinned
parameter schemas plus closed parameter fields. Accept only the exact known
bundled-bubblewrap fallback warning with absent/null optional details, path and
range; any other warning, including unsupported security controls, fails closed.
Accept remote control only in `disabled` state with no environment binding.
Keep warning text, paths and installation identifiers private: do not log or
publish their contents. Existing private credential-filtered stderr bounds stay
unchanged. Unknown notifications, client/tool requests, malformed metadata,
extra fields, unexpected identities and unsupported controls remain rejected.
Catalog discovery must not silently queue and ignore unhandled notifications.

During a bound turn, the worker may consume the native `warning` about the
configured `skip_host_skill_discovery` feature. Require the exact observed
message naming only that feature and the configured native home's
`config.toml`, the current thread ID, and exactly the two schema fields
`message` and `threadId`. This applies also to a notification queued while
awaiting the turn/start response.

When resuming a thread with a different model, consume the observed native
model-switch warning as private metadata. Require the same two fields and
current thread ID, with the exact message naming the confirmed, non-rerouted
model from the receipt acknowledged at the delta base and the requested native
model. Resolve both against the admitted catalog. Other thread warnings
fail closed.

During a bound turn, consume the native `account/rateLimits/updated`
notification as private informational metadata. Validate the pinned notification,
snapshot, and nested object schemas with undeclared properties rejected. The
metadata must not enter a room reply, effective settings, usage calculations,
worker receipts, or logs. Do not fetch account data. RPC errors, failed turns,
and unexpected notifications continue through their existing failure paths.

On continuation, Codex may send a usage notification for the previous turn
while the worker awaits the new turn's start response. Discard only schema-valid
`thread/tokenUsage/updated` notifications queued before that response that
match the resumed thread and the completed receipt acknowledged at the delta
base revision. Use the locally stored native turn ID from that receipt.
The discarded event has no effect on the new turn's usage or reply. Foreign
identities, a reused native turn ID, and previous-turn events received after
the start response remain errors.

On app-server turn failure, the worker may emit one diagnostic line containing
fixed labels for the protocol phase, failure checkpoint, last observed method,
and existing error code. An unrecognized method maps to a fixed label. Never
include native message bodies, error text, local paths, IDs, or credentials.
The live supervisor may retain up to eight matching diagnostics from its
owned worker container in the private attempt directory before cleanup.

Keep the CLI, fixed catalog/tool controls, no-tools policy, read-only workspace,
service-owned native home, authentication, credential isolation, model defaults,
limits, recovery and public APIs unchanged. Do not import host config/sessions.

Required verification: first demonstrate RED then GREEN for a synthetic
real-shape timestamped startup sequence in catalog and turn paths, and negative
metadata, extra-field, schema, remote-state, unknown-method/tool-request and
security-warning cases. Run all AGENTS.md checks. Separately, the root executor
must prove actual initialize/model-list through this adapter in a network-none
production-image fixture, rebuild the immutable ARM64 image from clean final
source and repeat package/native-policy checks without provider/model requests.
Synthetic tests alone do not close this regression or Task 9. Prior native
AMD64/MSRV evidence remains attributable only to its original tested source.
Source/image publication and changed-input activation retain separate approval.


### Local synthetic verification checkpoint — 2026-11-23

Before changing production code, the timestamped startup catalog and turn
regressions both failed with `RuntimeUnavailable` (0 passed, 2 failed). After
the correction, both succeed. The final host `cargo test --locked` run passes
50 tests: 1 unit, 20 app-server, 5 catalog/usage, 14 receipt/recovery, 5 tool-policy
and 5 worker-service tests. The four added app-server tests cover 9 accepted
catalog/turn sequences, 69 rejected notification sequences and timestamped
response refusal, including absent and signed-negative timestamps as permitted
by the pinned schema. The warning/remote fixtures are synthetic and retain no
real paths, credentials, remote identities or native session contents.

The first sandboxed full-suite attempt stopped at the unchanged descendant
process test because spawning `/bin/ps` returned `Operation not permitted`.
The required unrestricted rerun passed that test and the full suite without
changing tests, controls or limits. This is host synthetic verification only;
the separately required actual production-image adapter catalog, immutable ARM64
rebuild and native package/policy checks remain with root execution. No provider
or model request, publication or changed-input activation occurred here.

`cargo fmt --check`, `cargo clippy --locked --all-targets -- -D warnings`,
contract-pin verification (144 files), dependency notices (478 retained legal
files / 276 locked crates plus Ratatui), exact tool-catalog verification (11
descriptors), documentation checking (164 local links) and `git diff --check`
also pass. Pinned vendor files, Cargo.lock, CLI, controls and policy proofs were
not modified. These results do not extend earlier native AMD64/MSRV CI evidence.
