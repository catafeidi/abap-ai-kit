---
name: rap-implementation
description: Platform facts and pitfalls for implementing the ABAP RESTful Application Programming Model (RAP) on S/4HANA and the SAP BTP ABAP environment, with error messages word for word. Use when writing or debugging RAP business objects - behavior definitions (BDEF), behavior pools and local handler classes, savers (with additional save), EML (READ/MODIFY/COMMIT ENTITIES, IN LOCAL MODE, dynamic EML with OPERATIONS, derived types, RTTI), managed and unmanaged BOs, draft (Edit, Activate, Discard, Prepare, draft tables), early numbering, feature control, authorization master, privileged mode, business events, CDS table entities (DEFINE TABLE ENTITY), composition trees, projections, OData V4 service bindings, service consumption model and OData V4 client proxies, Fiori Elements V4 messages (toast vs object page line, strict handling, state messages), value helps, custom entities with IF_RAP_QUERY_PROVIDER, CDS enumerated types, application jobs (cl_apj_rt_api), application log (cl_bali), bgPF, ATC findings in RAP code, RAP unit tests, and ARC-1 / ADT write behaviour. Triggers include "BDEF", "behavior definition", "behavior pool", "EML", "MODIFY ENTITIES", "COMMIT ENTITIES", "draft", "table entity", "RAP dump", "BEHAVIOR_ILLEGAL_STATEMENT", "CX_RAP", "Proceed anyway", "Implementation missing for method".
---

# RAP implementation: platform facts

The rules to follow are in the kit guideline `guidelines/abap/rap.md` (read it before writing RAP
code). This skill holds the facts behind them: what activates, what dumps, which error message means
what, and which tool behaves how. Open `references/platform-notes.md` and search it for the error
message, statement or keyword you are dealing with.

## How to use it

1. **Before writing** a BDEF, handler, saver, draft BO, table entity or dynamic EML: read the matching
   section of `references/platform-notes.md` (the headings follow the order of a typical BO build).
2. **On an activation error or a dump:** search the notes for the exact message text or dump name
   (`BEHAVIOR_ILLEGAL_STATEMENT`, `MISSING_CID`, "is not activated for entity", …). The notes quote
   messages word for word for this reason.
3. **Trust level:** every fact carries one.
   - **Confirmed:** error message, code completion or generated code on a real system.
   - **Observed:** seen on a system, cause not certain.
   - **Documented:** SAP documentation only.
   - **Extrapolated:** derived from a confirmed case.

   Treat Observed and Extrapolated as hypotheses: check them on your release before you build on
   them. Releases differ; when a fact contradicts what your system does, your system wins.
4. **Evidence order for new questions:** the target system (activation, generated code, ADT), then the
   ABAP keyword documentation and SAP Help for ABAP Cloud, then other sources. Blog posts often belong
   to an older API generation.

## Adding facts

When you learn a new platform fact in a project, it belongs in the project notes first. Propose it for
this skill only when it is generic: no customer, project, package, system or object names, no dates,
the error message word for word, and a trust level.
