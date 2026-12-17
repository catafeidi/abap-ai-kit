# RAP / ABAP implementation: platform facts

Facts from implementation and debugging work on S/4HANA and SAP BTP ABAP environment systems. One
fact per bullet; error messages word for word so that a search finds them. Trust levels:
**Confirmed** (seen on a system: message, completion, generated code), **Observed** (seen, cause not
certain), **Documented** (SAP documentation only), **Extrapolated** (derived from a confirmed case).
Placeholders: `<Root>`, `<Child>`, `<BO>`, `<alias>`, `<field>`.

---

## 1. RAP managed: basics

- UUID key filled by the framework: `field ( numbering : managed, readonly )`. Plain `readonly` is a
  dead end. **Confirmed.**
- The projection BDEF releases every operation (`create`, `update`, `delete`, draft actions) one by one
  with `use`. A missing one only makes the button disappear in the preview, without an error.
  **Confirmed.**
- `lock master | dependent by _X` and `authorization master (…) | dependent by _X` stand before the `{`
  of the behavior body, not inside it. Otherwise: parser error "… was expected, not 'lock'".
  **Confirmed.**
- A composition child declares no `create;` / `internal create;` of its own. Creation belongs to the
  parent's association (`association _Child { create; }` or `{ internal create; }`). Otherwise: "'create'
  is not allowed in entity X. Instead, the activation … takes place in entity Y using association
  _Child". Children are created only through `CREATE BY \_Association` on the parent;
  `MODIFY ENTITIES … ENTITY <Child> CREATE` fails with "operation 'CREATE' is not activated for entity
  X". **Confirmed.**
- `CREATE BY \_Association` on an existing parent: `%tky` + `%target`. Use `%cid_ref` only for a parent
  created with `%cid` in the same EML statement (otherwise dump `CX_RAP_INVALID_CID_REF`). Type:
  `TYPE TABLE FOR CREATE <Root>\_Association`. **Confirmed.**
- `READ ENTITIES … ENTITY X BY \_Association`: `FIELDS (…)` comes before the value source
  (`WITH VALUE #(…)` / `WITH CORRESPONDING #(…)`). The other order gives a misleading follow-up error
  ("FIELDS (…) is not valid", "field X is unknown"). **Confirmed.**
- In the transactional phase (validation, determination, numbering, feature control) read your own BO
  with `READ ENTITIES … IN LOCAL MODE`, not with `SELECT`. SQL does not see the transaction buffer. For
  validations ADT warns "Unprivileged SQL … violates transactional contract VALIDATION ON SAVE".
  Other BOs: `READ ENTITIES OF <BO>`. **Confirmed.**

## 2. CDS and metadata extensions: syntax

- `@UI.facet` belongs in the block `annotate view … with { }`, not in the header. **Confirmed.**
- `RETURNING` parameters cannot construct a table type inline; declare it with `TYPES` first.
  **Confirmed.**
- A generic `TYPE data` importing parameter needs a local variable with a concrete type, not
  `VALUE #(…)`. **Confirmed.**
- A custom entity creates no ABAP type with a predictable name; declare your own structure or table
  type. **Confirmed.**
- Reserved words cannot be CDS element names (`LABEL`, `MODE`, `PAGES` and others); use a technical
  alias. **Confirmed.**
- `@EndUserText.label` has at most 40 characters. **Confirmed.**

## 3. OData V4 service binding

- `OData V4 - UI` needs draft for create and update in the generic preview. Managed without draft
  writes reliably only with the binding type **Web API**. **Confirmed.**
- The ADT data preview does not work for custom entities with a query provider class. Use an
  `IF_OO_ADT_CLASSRUN` console class instead. **Confirmed.**
- Publishing a service binding right after activation can fail on the first attempt with "Inbound
  service … does not exist"; the second attempt works. **Observed.**
- `@AccessControl` on a projection warns "not allowed" when the base view has no access control; it
  still activates. **Confirmed.**
- An element typed with a built-in type (`abap.char(n)`) gets no `Common.IsUpperCase` in the V4
  metadata, so Fiori elements sends filter input as typed: lower-case input finds nothing on
  upper-case keys. Typed with a data element whose domain does not allow lower case (for a plant the
  released `WERKS_D`), the element gets `Common.IsUpperCase` and the filter converts the input. The
  technical type stays the same, so no data conversion. A browser with cached metadata needs a reload
  without cache. **Confirmed.**
- `@ObjectModel.text.element` on the key plus `@UI.textArrangement` shows "Name (Key)" in the list
  and in the filter token; with `@Consumption.valueHelpDefinition` on a `#VALUE_HELP` view the filter
  gets the F4 dialog with search. **Confirmed.**

## 4. Service consumption model and OData V4 client

- The consumption model generates a model provider class and a factory, not a CDS entity you can
  `SELECT` from. Proxy: `/iwbep/cl_cp_factory_remote=>create_v4_remote_proxy( … iv_relative_service_root
  = '' )`. **Confirmed.**
- Access goes through request and response objects, not SQL or EML. The response is always an
  `IMPORTING` parameter, never `RETURNING`. **Confirmed.**
- Destination: `cl_http_destination_provider=>create_by_comm_arrangement( comm_scenario service_id
  [comm_system_id] )`. The communication arrangement holds the service URL; the search uses these
  values, not an arrangement name or UUID. No hit: exception `cm_http_dest_prov` 011; several hits: 010.
  An administrator creates the arrangement. **Confirmed.**
- Read request: `set_top` / `set_skip` (explicit paging; a loop for large sets is extrapolated),
  `set_orderby`, `set_select_properties`, `request_count` (`$count`), `track_changes`, filters through
  `create_by_range`. Response: `has_next` / `get_next`, `get_count`, `has_delta_link`. **Confirmed.**
- Bound action chain: `create_resource_for_entity_set → navigate_with_key → bind_action →
  create_request → execute`. `create_request_for_action` does not exist. **Confirmed** (open: the key
  `is_active_entity` with draft).
- `$expand` of a navigation property works through the proxy. The generated structure type of the
  entity has no component for the expanded property: use your own structure type with a nested table.
  One page with 100 main records and their children in one request was about twice as fast as five
  follow-up requests with a filter (a filter with 20 keys per request works). **Confirmed.**
- Whether a service returns a delta link depends on the delta capability of the CDS view and its
  activation in the ERP. For CDI extraction views the view sets the extraction type (full / delta). A
  communication scenario sees only views released through an authorization group (SAP Note 3118974).
  **Documented.**

## 5. Platform and environment differences

- S/4HANA on-premise (2023 and later) has no native service consumption model for OData (only web
  and RFC consumption); the BTP ABAP environment has it. **Confirmed.**
- `CL_ABAP_BEHVDESCR`, `CL_ABAP_STRUCTDESCR->GET_DDIC_FIELD_LIST` and typed access to `DFIES` elements
  are not released in ABAP Cloud. Activation fails, or a runtime dump `CALL_METHOD_NOT_PERMITTED`
  ("The use of element FIELDNAME of Table DFIES is not permitted"). **Confirmed.**

## 6. CDS aspects: not usable in RAP / OData

- Customer-defined CDS aspects (`DEFINE ASPECT`) are blocked for RAP and OData according to the ABAP
  keyword documentation (BTP ABAP environment 2408 up to at least 2605). **Confirmed.**
- A CDS view entity in a RAP BO does not take over aspect fields through `INCLUDE ASPECT`; write the
  fields out. **Confirmed.**

## 7. Composition trees with several levels (classic view / table)

- `lock` and `authorization dependent by` must point to the actual root. From three levels on, the
  grandchild needs an extra association to the root used only for lock and authorization (SAP pattern
  `I_BookSuppl_M` / `I_Travel_M`). **Confirmed.**
- With `define view entity` / `define table`, associations and compositions stand before the `{`
  field list (for table entities: inside the list, section 8). **Confirmed.**
- Projection views redirect inherited associations (`redirected to parent`, `redirected to
  composition child`) without their own `on`; `provider contract` is forbidden there. **Confirmed.**
- Timestamp fields in `define table`: `abap.utclong` (with the prefix). **Confirmed.**
- A `$self` action that runs an internal `MODIFY ENTITIES … UPDATE` still needs `update;` on the
  entity plus `field ( readonly )` on every affected field. Otherwise: "operation 'UPDATE' is not
  activated". **Confirmed.**
- `IN LOCAL MODE` is allowed only inside the BO's own behavior implementation, including a global
  helper class the handler calls (section 12.2). External callers (unit tests, console classes) use
  normal EML. A violation activates with only a warning ("execution checks whether call is made within
  the implementation of behavior definition …"); the dump comes at runtime. **Confirmed.**
- Table entity names have at most 25 characters (other CDS objects: 30), counted **with** the
  namespace (ABAP keyword documentation `ABENCDS_DEFINE_TABLE_ENTITY`, `ABENCDS_GENERAL_SYNTAX_RULES`).
  25 characters including a namespace activate; 26 do not. A name that is too long is a naming
  problem (abbreviate), not a reason to fall back to a classic `DEFINE TABLE`. **Confirmed.**

## 8. CDS table entities (`DEFINE TABLE ENTITY`)

**Syntax and types**
- Associations and compositions stand inside the `{ }` element list (`_Y : composition of exact one to
  many Target;`, `_Y : association to parent Target on …;`), without an `as` alias. Cardinality only in
  words (`to one`, `to exact one`, `to many`, `composition of many`); `[0..1]` / `[0..*]` is rejected
  ("Use TO [ONE/MANY/EXACT ONE]", "Use OF [ONE/MANY/EXACT ONE]"). **Confirmed.**
- A table entity as BDEF root: `define root table entity` (otherwise "not a root entity or is not
  released for BEHAVIOR implementations"). The BDEF itself has no `root` before `define behavior for`
  (parser error). A projection on a root table entity also needs `root` and `provider contract
  transactional_query` (otherwise only a warning). **Confirmed.**
- `abap.string` always needs an explicit `null`. `abap.boolean` is not a valid base type (not in
  abstract entities either): use `abap.char(1)`. `abap.dats` is rejected ("Data type DATS is not
  allowed for fields"): use `abap.datn`. **Confirmed.**
- `not null` written out can be rejected ("Unexpected word 'not'"); leave it out and use only `null`
  for nullable fields. Depends on release and system. **Confirmed.**
- A field with a CDS enumerated type must not carry an explicit `null` ("Columns with CDS enumerated
  types must not contain NULL keyword"). **Confirmed.**
- A quantity field needs `@Semantics.quantity.unitOfMeasure: '<unit field>'` on every table entity that
  uses it, even when the unit field is in the same entity. Otherwise: "reference information missing
  or data type wrong". **Confirmed.**
- `null` on a non-key field requires `INDICATORS NULL` in ABAP SQL on every `SELECT` / `MODIFY` /
  `WHERE` on it. Otherwise activation error "SQL modification of persistence with null definition
  without INDICATORS NULL". Leave out `null` for fields that are never null. Not checked for EML.
  **Confirmed.**
- `@AbapCatalog.deliveryClass` in word form: `#APPLICATION_DATA`, `#CUSTOMIZING_DATA`. `#A`, `#C`,
  `#CUSTOMIZING` → "Invalid annotation enum value". The ARC-1 syntax check does not check the value;
  the error appears at activation. **Confirmed.**
- These annotations are enough: `@EndUserText.label`, `@AbapCatalog.deliveryClass`,
  `@ClientHandling.type`. Rejected: `@AbapCatalog.enhancement.category`, `@AbapCatalog.dataMaintenance`,
  `@ClientHandling.algorithm`, `@AbapCatalog.tableCategory`. **Confirmed.**
- `@ClientHandling.type: #CLIENT_DEPENDENT` needs no client field; an explicit one (`abap.clnt`) is
  forbidden, the client becomes the first key automatically. Active and draft persistence of the same
  entity need the same `@ClientHandling.type`: a mismatch activates and dumps at runtime
  (`CX_CSP_SRV_METADATA_BDL`). A later change from client-independent to client-dependent can block the
  activation. **Confirmed.**

**BDEF rules**
- A table entity has only one `association to parent`. From the grandchild level on, lock and
  authorization need a second, real association to the root (`association to exact one <Root> on
  $projection.<FK> = _Alias.<Key>;`, not `to parent`) plus a technical, denormalized FK field on the
  grandchild, filled by a determination `on modify { create; }` that reads it through the parent
  association (`READ ENTITIES … BY \<parent association> FIELDS (…) RESULT DATA(parent) LINK
  DATA(links)`). A path expression through the parent association in the ON condition fails with a
  misleading message that proposes a name. **Confirmed.**
- `persistent table X` in the BDEF of a table entity is forbidden. **Confirmed.**
- `strict ( 2 )` requires `lock` and `authorization` on every entity, whatever
  `@AccessControl.authorizationCheck` says. **Confirmed.**
- Composition, parent and grandparent associations also appear as a bare `association _X;` in the
  BDEF block. **Confirmed.**
- `field ( numbering : managed )` only on the node's own new key component. **Confirmed.**
- The whole composition tree lives in one BDEF; only the root block has `managed implementation in
  class … unique;`. **Confirmed.**
- A local handler class (`INHERITING FROM cl_abap_behavior_handler`) needs DEFINITION and
  IMPLEMENTATION in the `implementations` include, and the global behavior pool needs `FOR BEHAVIOR OF
  <root entity>`. Otherwise: "Local classes of CL_ABAP_BEHAVIOR_HANDLER can only be derived in the Local
  Definitions/Implementations of a global BEHAVIOR class". **Confirmed.**
- An action with `get_instance_features` needs `action ( features : instance ) X result [1] $self;`.
  **Confirmed.**
- `authorization master ( global )` without an implemented `FOR GLOBAL AUTHORIZATION` handler activates
  with a warning; afterwards every EML access dumps (`CX_RAP_HANDLER_NOT_IMPLEMENTED`). **Confirmed.**
- `authorization master ( none )` activates on a table entity root (the ARC-1 preflight wrongly
  rejects it, section 10). **Confirmed.**
- `RESUME` is a reserved BDEF action name ("is reserved for use with 'draft'"), also without draft.
  **Confirmed.**
- `TYPE TABLE FOR UPDATE / CREATE`: the root is the plain CDS / BDEF name without a backslash;
  `\\` + alias = another entity of the same tree; a single `\` = an association. Mixed up: "is not an
  entity for which BEHAVIOR can be defined". **Confirmed.**
- `field ( readonly : update )` locks only `update`; on `create` the field can still be set from
  outside. **Confirmed.**
- A peer association between two composition children of the same root is a normal `association to
  exact one`. **Confirmed** (activation only).
- `static action X parameter P result [1] R;` with abstract entities `P` and `R` activates.
  **Confirmed** (activation only).

**Operation**
- Removing columns from a table entity with existing rows (including BDEF field lists, pool and tests)
  can be activated in one batch; the other values stay. Back up the rows first anyway. Renaming all
  fields lost the content; dependent views block renaming in one step, so change tables and views in
  steps. **Confirmed.**
- ABAP SQL (`MODIFY … FROM TABLE`, `DELETE … WHERE`, `SELECT COUNT(*)`) on your own table entity works
  from ABAP Cloud classes; with `CLIENT_DEPENDENT` the client is set. Two `MODIFY … FROM TABLE` rows
  with the same key: the last one wins and `sy-dbcnt` counts both. `INSERT … FROM @wa` on an existing
  key: `sy-subrc = 4`, no dump; usable as a per-key lock (simultaneous starts with one winner).
  **Confirmed.**
- ABAP SQL on the table of a BO with `internal` operations runs without limits from other code of the
  same software component; the protection exists only on the EML side. **Confirmed.**
- Table entities can hold a full RAP composition tree as active and draft persistence and carry
  behavior themselves ("ABAP Cloud successor of DDIC database tables", ABAP 9.14). As draft
  persistence they need no separate draft query view for DCL. `with draft` works although a roadmap
  page announced it for later: a roadmap is not proof of availability. **Confirmed.**
- Availability: BTP ABAP environment from 2502 (ABAP 9.14). **Confirmed.** S/4HANA Cloud Public Edition
  and on-premise / private cloud: not verified. Table entities cannot be extended and do not support
  analytics. **Documented.**
- A table entity is DDL source and is written as `DDLS` in ADT / ARC-1. `SAPWrite create type=TABL`
  always creates a classic `define table` stub; an `update` with table entity source then fails ("Can't
  save due to errors in source"). Fix: delete the stub, create it as `DDLS`. **Confirmed.**
  Creating it as `TABL` with a name longer than 16 characters fails at once with "Select a shorter name
  for …" (the classic table limit), although a table entity allows 25; nothing is created then.
  **Confirmed.**

## 9. Draft, authorization, write paths

**Draft with table entities**
- Every composition node needs its own draft table entity with
  `include SYCH_BDL_DRAFT_ADMIN_INC.* signature only;`. Use the unnamed form; the named form
  `"%admin" : include …` does not activate for table entities (ignore lint hints about it).
  **Confirmed.**
- `with draft;` on BDEF level plus `draft table <name>` in every `define behavior for` block.
  `with draft` requires `lock master total etag <field>`: an own field (`abap.utclong`,
  `@Semantics.systemDateTime.lastChangedAt: true`) on active and draft persistence. Every composition,
  `to parent` and `dependent by` association needs `{ with draft; }`; compositions need `{ internal
  create; with draft; }`. Every draft node needs at least `internal update;` / `internal delete;`.
  **Confirmed.**
- Projection BDEF: `use draft;`, `use etag;`, and every operation and draft action with its own `use`.
  Draft actions of the base BDEF: Edit, Activate (optimized), Discard, Resume, `draft determine action
  Prepare`. **Confirmed.**
- A `validation … on save` in a draft BO belongs in `draft determine action Prepare { validation …; }`
  (otherwise warning "is not assigned to any determine action"). Child validations:
  `validation <child alias>~<name>;`. A validation triggered by `{ field <field>; }` without
  `create` / `update` does not fire when another field of the entity changes. **Confirmed.**
- **Early numbering runs again when the draft is activated.** The draft row already exists then, so an
  "already exists" check in the numbering may count only the active instance; otherwise saving fails
  on its own draft. A unit test in one transaction does not show this. **Confirmed.**
- **Singleton (exactly one row):** `early numbering` sets a fixed key; `create ( features : global )`
  with a `FOR GLOBAL FEATURES` handler (`%create = if_abap_behv=>fc-o-disabled`) switches *Create* off
  once the instance exists, active or draft. Read existence with EML, with `%is_draft` on and off, not
  with SQL. Reject a second creation in the numbering (`failed` + message). **Confirmed.**
- `field ( readonly )` on a change field already stops `UPDATE FIELDS (<etag>)` in the compiler ("The
  field … cannot be modified"). Without `readonly`, an ETag sent with EML is not checked (an old ETag is
  accepted and replaced): EML has no optimistic lock. The root ETag is the total ETag; a child change
  sets it, a root change leaves the child ETag unchanged. **Confirmed.**
- The framework sets `LastChangedAt` (`@Semantics.systemDateTime.lastChangedAt`) only at the real save;
  `COMMIT ENTITIES IN SIMULATION MODE` does not show it. **Confirmed.**
- EML draft cycle: `CREATE` with `%is_draft = if_abap_behv=>mk-on` creates a draft directly.
  `EXECUTE Activate` and `EXECUTE Edit` need `AUTO FILL CID WITH VALUE` (without it: short dump
  `CC/C:MISSING_CID`). `Edit`: `%param-preserve_changes` (type `BOOLE_D`, `abap_true`). `Discard` does not
  accept `AUTO FILL CID` and has no `%is_draft` input. **Confirmed.**
- **An edit draft locks the active instance**, also across sessions. `MODIFY … UPDATE` on it fails with
  `FAILED` ("You can't edit this instance at the moment. It's currently locked."). An abandoned draft
  (session ended without `Discard`) keeps the lock until a `Discard` from a new session; an automatic
  clean-up is not proven. Technical writers (interfaces, jobs) are affected. **Confirmed.**

**Own instance action on a draft BO**
- An action does not write its own tables in the interaction phase. Pattern: put the result into a
  static buffer class; the saver (`with additional save`, `save_modified`) writes it in the late save
  phase and empties the buffer. `save_modified` is called also for an action that changed no instance.
  **Confirmed** (console test with `COMMIT ENTITIES`; call from the app not checked). The saver does not
  allow `cleanup` (redefinition rejected); the buffer lives in the session until a save takes it, so the
  handler replaces entries with the same key.
- Touching the instance (for example `LastChangedBy` through EML) only to start the save sequence moves
  the total ETag; without `result [1] $self` the second click then fails: "Your changes could not be
  saved. Refresh the data …". EML checks no ETag, only a click test shows it. Not needed: the save phase
  runs anyway. **Confirmed.**
- Showing state: calculated fields of the projection with `@ObjectModel.virtualElementCalculatedBy:
  'ABAP:<class>'` before `virtual <name> : <type>`, the class implements
  `IF_SADL_EXIT_CALC_ELEMENT_READ`; `calculate` fills `ct_calculated_data` by index, component names in
  upper case. `side effects { action <A> affects $self; }` is in the base BDEF; there is no `use side
  effects` in the projection. **Confirmed.**

**Background work from an action (job API, bgPF, commits)**
- Handler and saver form one RAP transaction; the handler has the MODIFY contract: no database change,
  no `COMMIT` / `ROLLBACK`, no bgRFC (`CALL FUNCTION … IN BACKGROUND UNIT`), no save call. Database
  changes and bgRFC only in the late save phase (`save_modified` / `save`), without `COMMIT` there too.
  **Documented** (ABAP keyword documentation, "Restrictions in RAP Handler and Saver Methods").
- Application job API in the handler: `cl_apj_rt_api=>schedule_job` writes the job tables with
  `INSERT`. Short dump `BEHAVIOR_ILLEGAL_STMT_IN_CALL` ("Statement INSERT <dbtab> is not allowed with
  this status", caller `CL_APJ_RT_JOB_CONTROLLER`). **Confirmed.**
- bgPF in the handler: `save_for_execution` on a process from `cl_bgmc_process_factory` gives short dump
  `BEHAVIOR_ILLEGAL_STATEMENT` ("Statement CALL <save> is therefore forbidden"). **Confirmed.** Both
  belong in the save phase.
- Job API from a RAP BO: no `start_immediately` (the API then runs an implicit `COMMIT WORK`); use
  `is_start_info-timestamp` with the current time ("can start with a delay, depending on load").
  **Documented** (SAP Help "Maintaining Application Jobs Using an API").
- `COMMIT` / `ROLLBACK` are not allowed in bgPF, RAP handlers and savers, locally consumed RAP events
  and classified APIs. A bgPF operation is one database LUW; a run with many commits (per-page `COMMIT
  ENTITIES`) does not fit and belongs in an application job. **Extrapolated** from the documentation.
- What works: the handler checks and records the request (static class) and changes nothing on the
  instance; the saver (`save_modified`) schedules an application job with a start time ("Job … has
  been scheduled"). The job runs under the calling user. In the saver, an error of the job API
  (`et_message`) can only be reported through `reported`; the job name does not reach the caller.
  **Confirmed.**
- Console classes, jobs and background runs are not a RAP transaction: job API with
  `start_immediately`, `COMMIT WORK` and ABAP SQL work there normally. **Confirmed.**

**`internal` operations and an action as entry point**
- A BO with `internal create/update/delete` and `static action <name> parameter <abstract entity>` can
  be reached from outside only through the action; the action writes with `MODIFY ENTITIES … IN LOCAL
  MODE`. A `MODIFY … CREATE` on an internal operation from outside compiles (warning) and ends in short
  dump `BEHAVIOR_INTERNAL_ACCESS` ("Internal operations can only be called by the implementation
  itself"), not in `FAILED`: the protection works but cannot be caught. Calling the action needs `AUTO
  FILL CID WITH VALUE #( … )`, also for a static action in a `strict ( 2 )` BO. A deep action parameter
  is not available as `%param-<association>` (flat ones are; deep parameters: 12.2). **Confirmed.**
- `DELETE` of the root of a managed composition tree also deletes the children; `UPDATE` of the root
  leaves them unchanged. **Confirmed.**

**Authorization**
- `authorization master ( global )` with handler `get_global_authorizations` (`AUTHORITY-CHECK OBJECT
  '<object>' ID 'ACTVT'`, result `%action-<name> = if_abap_behv=>auth-unauthorized`, `define own
  authorization context { '<object>'; }`). Without the authorization: no dump, but `FAILED` with
  `%fail-cause = if_abap_behv=>cause-unauthorized` (`REPORTED` empty). `AUTHORITY-CHECK` on an object
  the user does not have at all: `sy-subrc = 12`. **Confirmed.**
- **`with privileged mode disabling <context>` enables privileged mode** and removes the check:
  `MODIFY ENTITIES OF <BO> PRIVILEGED … EXECUTE <action>` then runs without the authorization, and any
  consumer can say `PRIVILEGED`. To keep the check, leave the clause out of the BDEF. The dynamic form
  has no `PRIVILEGED`. **Confirmed.**
- Activity `16` (execute) of field `ACTVT` can be selected in a custom IAM app and business role and
  works. In an application job the scheduling user's authorizations apply; adding or removing the role
  takes effect at the next job run. **Confirmed.**

**Business events**
- Events are raised only through `RAISE ENTITY EVENT` in the saver (`save_modified`, `with additional
  save`). EML create / update / delete trigger them; ABAP SQL never does. A local event handler (`CLASS …
  FOR EVENTS OF <BDEF>`, inheriting from `CL_ABAP_BEHAVIOR_EVENT_HANDLER`, in the `implementations`
  include) runs asynchronously, 0.1 to 0.2 s after the commit; 1,000 events of one commit arrive in one
  call. Database writes there need `cl_abap_tx=>save( )`. An EML update with unchanged values still
  raises `updated` when the saver raises an event per update entry. **Confirmed.**
- `field ( readonly ) <field>;` in the **projection** BDEF locks the field for the app (OData), not for
  EML on the BO below (ABAP keyword documentation `ABENBDL_FIELD_PROJECTION`). **Documented**
  (activation confirmed, app not checked).

**Messages of an action in Fiori Elements (OData V4)**
- The same success message (`reported-<alias>`, `severity-success`, bound to `%tky`) is shown
  differently depending on whether the action returns its instance. With `result [1] $self`: a coloured
  status line at the top of the object page. Without a result: a toast that disappears after a few
  seconds. The instance can be returned unchanged (`READ ENTITIES … IN LOCAL MODE`, return as `%param`);
  nothing has to be touched. **Confirmed.**
- Background (SAP Help "Using Messages", Fiori Elements V4): an action that returns an entity also
  requests the messages of the entity; a message about the whole object is shown as a status line;
  transition messages without a result go to the message dialog, a single success message to a toast.
  In edit mode, bound messages sit behind the message button of the footer. Not measured: warnings,
  errors and several messages per call with a result. **Documented.**

**Warning and "Proceed anyway?" (strict handling)**
- A `severity-warning` message in an action (or at save and activate) makes the app ask "Proceed
  anyway?". Fiori Elements sends `Prefer: handling=strict`; the backend treats warnings like errors
  (HTTP 412); confirming repeats the request without the header (SAP Help "Confirmation Popups",
  "Strict Handling"). So the action runs twice: mind actions that call external systems. A
  `severity-information` does not trigger the question. The question is **Confirmed**; the second run
  is **Documented**.

**State messages of a field validation**
- A finding of a `validation … on save` that should mark a field and stay until fixed is a state
  message: in `reported`, `%state_area = '<validation name>'`, `%element-<field> = if_abap_behv=>mk-on`
  (one flag per field) and `%msg`. First add one entry per instance with only `%tky` and `%state_area`
  (no `%msg`): it clears the area's old messages; otherwise a fixed finding stays. A message on a child
  also needs `%path-<parent alias>` with the parent key. The app shows them only when the validation is
  attached to `Prepare` of the root (SAP Help "Developing Validations"). `%element` flags can be set
  dynamically with `ASSIGN COMPONENT '<FIELD NAME UPPER CASE>' OF STRUCTURE line-%element`.
  **Confirmed.**
- A determination with a `field` trigger runs on create with the field set and on **every** write of
  the field, even with the same value; it cannot tell whether a user or code set it. To make it skip
  changes of your own code, record those instances in a static variable of the behavior pool (public
  in the global part, readable from the local handler) whenever the field is in `%control`; the
  determination skips and removes them. Valid within one transaction. `side effects { field X affects
  field Y, … }` makes the app re-read fields a determination changed. **Confirmed.**
- A change to a child row does not trigger a validation of the root. Creating a child row alone in the
  draft passed `Prepare` and `Activate` and was saved, although the root validation would have
  rejected it. Fix when the row belongs to the root's consistency: the child's determination (`on modify
  { create; }`) also changes the root, so the root validation runs. A second validation on the child
  would duplicate messages. Deleting a row and rows saved earlier still escape the check.
  **Confirmed.**
- Input that the consumer silently ignores (a filter value a downstream component does not support)
  must be rejected by a validation; nothing else tells the user. **Confirmed.**

**Value helps and custom entities**
- When the source view is exposed in the service, a value help view from
  `@Consumption.valueHelpDefinition` is exposed automatically; it does not need to be in the service
  definition (SAP Help, ABAP Cloud, "Simple Value Help"). **Exception:** a value help on an **action
  parameter** (annotation on the abstract entity) must be exposed in the service definition
  ("Development Constraints"). The older SAP Cloud Platform version of the page says the opposite; the
  ABAP Cloud version applies. This also holds for a custom entity with `IF_RAP_QUERY_PROVIDER` as value
  help. After changing the service definition, unpublish and publish the binding. **Confirmed.**
- After a change to a value help view, the service can still deliver the old value help (metadata
  cache): activate the projections that use it and their dependants (child projections, BDEF, service
  definition) together again; find them with the where-used list. If it still shows the old state,
  unpublish and publish the binding. **Observed.**
- A custom entity's query provider (`IF_RAP_QUERY_PROVIDER`) must handle the **whole** request. If it
  ignores a part (for example `get_sort_elements`), the framework answers HTTP 501 `RAP_RUNTIME/014`
  "Query not fully covered by implementation: Call to method … missing"; the list stays empty, no dump.
  A Fiori value help sends filter, `$orderby`, `$count`, `$top` and `$search`: sort with
  `SORT … BY (abap_sortorder_tab)`, search as substring, filter through `get_filter( )->get_as_ranges(
  )`, page through `get_offset( )` and `get_page_size( )`. On BTP the gateway error log cannot be read;
  read the response text in the browser's network tab. **Confirmed.**

## 10. Tools, process and pitfalls

**Process**
- Before every write to a package, check whether a transport is needed (ARC-1 `SAPTransport check`);
  do not guess.
- Build only what was asked for. Extra layers "for completeness" get removed again.
- Quality threshold for ABAP changes: ATC (system variant) without priority 1. Fix priority 2 where
  possible without changing handler signatures or business compromises, otherwise give a reason.
  Priority 3 (style) may stay open.
- Destructive activation (removing or renaming columns) only after the backup output of the data was
  shown, not after a message that the backup "ran".
- Draft with `with additional save`: header `managed with additional save implementation in class …
  unique;`, saver = local class from `cl_abap_behavior_saver` with `save_modified`. `Activate optimized`
  sets every field in `update-<alias>-%control`. Read the old value from the active table with
  `SELECT … WITH PRIVILEGED ACCESS` (otherwise warning "Unprivileged SQL … SAVE"). EML on a strict draft
  BO: `Edit` and `Activate` need `%cid` (short dump `MISSING_CID`) and `%key-…` instead of `%tky`;
  `Discard` has no `%cid`; `UPDATE FIELDS` ignores `%control`. A draft row deleted with SQL blocks the
  key ("key value is already in use"): clean up through `Discard` and EML delete. **Confirmed.**
- **"Implementation missing for method X" is often a compile error.** Activation says only this; at
  runtime the method is missing (`CALL_METHOD_NOT_IMPLEMENTED`; in tests
  `CX_SY_DYN_CALL_ILLEGAL_METHOD`; in the app `CX_SADL_DUMP_APPL_MODEL_ERROR`). Activating again does
  not help. Run the syntax check on the inactive version to see the real error. **Confirmed.**
- Message class through ARC-1: `SAPWrite update type=MSAG` inserts or changes each given number; the
  other messages stay (deleting not measured). **Confirmed.**
- The where-used list finds only static references; names used as text (dynamic EML, configuration,
  strings) need a text search. **Confirmed.**
- When a tool hint (lint, preflight) contradicts the SAP documentation, the activation on the target
  system decides. Lint / preflight were wrong about the named draft admin include, client handling
  heuristics and `authorization master ( none )`. **Confirmed.**

**ARC-1 / ADT behaviour**
- `create` often creates only the shell ("cannot be created without a package", even with a package)
  or leaves an object without source; follow with `update` and the full source. A `create` that stops
  before writing (for example in the preflight) leaves a dead object directory entry ("exists … but has
  no source code stored"; a new `create`: "Error when creating object directory entry"): use `update`
  with the same name instead. A transport check may report "no transport needed" here; read the
  inactive objects first. **Confirmed.**
- Parallel writes collide in the object directory; write objects one after another. **Observed.**
- A package (`DEVC`) in a transportable software component on the BTP ABAP environment, created
  through ARC-1 `create_package`, needs `responsible` = the internal ABAP user (the IAS e-mail is
  rejected), `transportLayer` = the layer of the super package ("Transport layer  is invalid; use layer
  … for superpackage …") and `recordChanges: true` ("Change recording must be activated for package
  …"). **Confirmed.**
- Launchpad page and space templates (`UIPG`, `UIST`) saved in the ADT editor stay **inactive** until
  they are activated (Ctrl+F3); the launchpad shows only the active version, also after a cache
  reload. The inactive-objects list shows them. ARC-1 cannot activate `UIPG`; activate it in ADT.
  **Confirmed.**
- Batch create / batch activation can report objects as "active" when only an empty stub is active
  (interface without methods, exception class without `INHERITING FROM`), even for a failed batch.
  Follow-up errors appear only at the consumers. After every batch or abort, check the inactive objects
  and read the sources, or tests and ATC run against the old state. **Confirmed.**
- The first activation after `create` + `update`, or after adding methods, sometimes reports
  "Implementation missing for method …" from the shell's state; up to three attempts without a change
  were needed. **Observed.**
- `edit_method` replaces only the method body (without `METHOD` / `ENDMETHOD`). Adding methods works only
  through `add_method` or an update of the whole include or source. Local test classes:
  `<local class>~<method>` (`ltc_*` → test classes include, `lhc_*` / `lcl_*` → implementations). A new
  test include needs `include=testclasses` with a full update. **Confirmed.**
- `edit_class_definition` drops ABAP Doc lines before `CLASS … DEFINITION` (for example `"! @testing
  <object>`); set them only through a full update. A global test class without `"! @testing` activates
  with "no test relation"; the package run still includes it. **Confirmed.**
- A console class (`IF_OO_ADT_CLASSRUN`) created with `create` + `update` can report "Class does not
  implement if_oo_adt_classrun~main method!" on F9; a change to the class definition (for example an
  empty `PRIVATE SECTION.`) and a new activation fix it. Console classes with local classes could not be
  activated: make helper classes global. **Observed.**
- The ARC-1 preflight rejects `authorization master ( none )` (`BDEF_INVALID_AUTH_MASTER_NONE`) although
  the system accepts it; write with `preflightBeforeWrite=false`. **Confirmed.**
- CDS simple types (`DEFINE TYPE`, `… ENUM`) are an object type of their own. A tool built for view and
  table entities cannot write them ("VIEW, TABLE, or ABSTRACT was expected instead of type", ghost
  object): stop and hand the user instructions for ADT. Referencing an existing simple type works.
  **Confirmed.**
- Create transportable non-source objects by hand in ADT (application log object, authorization object,
  business catalog, IAM app, role, job catalog entry and template).
  `CL_APJ_DT_CREATE_CONTENT=>create_job_cat_entry` with an empty transport request created an orphaned
  object (automatic IAM app `<name>_SAJC`); afterwards creating the template ("must not be used (due to
  ABAP language version)"), `delete_job_cat_entry`, deleting in ADT, search and moving all failed. Cause
  not certain. **Observed.**
- `set_api_state` with contract `C1` fails with "At least one API visibility has to be selected for
  release contract C1". Contracts `C1` / `C4` for classes and interfaces; release them in ADT.
  **Confirmed.**
- ARC-1 `SAPDiagnose unittest` with `resultFormat junit` returns 403; use the standard or `structured`
  format. A package run includes subpackages only with `includeSubpackages`. A runner limited to
  `HARMLESS` silently skips `RISK LEVEL DANGEROUS` methods. An end-to-end test with `COMMIT ENTITIES`
  needs a person (Eclipse with critical tests, or F9 on a console class). **Confirmed.**
- `generate_behavior_implementation` / `scaffold_rap_handlers` reliably derive all handler methods
  (actions, determinations) across several local handler classes from the BDEF. **Confirmed.**

**ATC (variant `ABAP_CLOUD_DEVELOPMENT_DEFAULT`)**
- Priority 3: strings in source ("Strings without text elements are not translated"); `COMMIT
  ENTITIES` without checking `sy-subrc`; ABAP Doc before `TYPES: BEGIN OF …` / `CONSTANTS: BEGIN OF …`
  → "ABAP Doc comment is in the wrong position" (use a normal `"` comment there; ABAP Doc only before
  single declarations).
- Priority 2 "sequential read": a loop with `WHERE` on a non-key field of a sorted table; loop without
  `WHERE` and test with `IF` in the body. "No WHERE condition" / "Select-Statement can be transformed":
  select only the columns you need; read a whole table only on purpose.
- **SQL injection finding (CVA, message 1118) for a dynamic data source `SELECT … FROM (name)`:** only
  three method groups count as protection: `CL_ABAP_DYN_PRG=>CHECK_TABLE_OR_VIEW_NAME_STR / _TAB`,
  `CHECK_TABLE_NAME_STR / _TAB` and `CHECK_WHITELIST_STR / _TAB`, and only when their **return value** is
  used further. `CHECK_VARIABLE_NAME`, RTTI names or own checks do not count; a pragma or pseudo comment
  is not possible. The accepted methods need a package list or a name list; if none fits, an ATC
  exemption remains. Quote `WHERE (condition)` values with `cl_abap_dyn_prg=>quote( )`; column names as
  constants.
- Fixed values of a domain (`DD07L`) have at most 10 characters (ARC-1 rejects longer ones at
  creation). A longer code gets no domain with fixed values but a `char(n)` field; its text comes from a
  value help or the message class. **Confirmed.**

## 11. CDS enumerated types (`DEFINE TYPE … ENUM`)

- Base type only `abap.int1/2/4` or `abap.char(len)` / `abap.numc(len)` with `len` 1 to 8
  (`ABENCDS_DEFINE_ENUM_TYPE`). Long readable values cannot be the stored value; they become the ABAP
  constant name (up to 30 characters, lower case) with a short technical value, and exactly one constant
  `= initial`. **Confirmed.**
- **Not usable in RAP / OData** (`ABENCDS_ENUMERATION_TYPES`). They work in CDS view entities,
  projections (cast with `PRESERVING TYPE`), custom and abstract entities and as ABAP typing, but not in
  DDIC objects. For RAP, implement a value set as a DDIC domain with fixed values; the enum type then
  only replaces constants in code. The constant names do not travel through OData. **Documented.**
- Conversion only with `CONV enum_type( base value )` / `CONV base_type( enum )`; an invalid value raises
  `CX_SY_CONVERSION_NO_ENUM_VALUE`. **Documented.**
- Domain fixed values (`DD07V-DOMVALUE_L`) have at most 10 characters and are only value help and
  display. A domain is not an ABAP type; it is used through a data element. Domains can be created
  through the XCO generation APIs. **Documented.**

## 12. Dynamic EML, generic write logic, operation

### 12.1 Configuration tables and determinations
- A `determination … on save { create; update; }` that changes its own entity with `MODIFY … IN LOCAL
  MODE` triggers itself: short dump `RAISE_SHORTDUMP`, `LCX_ABAP_BEHV_DETVAL_ERROR` "Infinite loop caused
  by cyclical triggering of on-save determinations". Trigger only on the business fields
  (`{ create; field a, b; }`), not on fields the determination writes. **Confirmed.**
- Business configuration app (**Documented**, not checked on a system): a Business Configuration
  Maintenance Object declares a service binding as configuration; the standard app *Custom Business
  Configurations* renders a Fiori Elements list. Requirements: binding OData V4 – UI; draft-enabled
  root; at most 2 levels (3 with "skip root entity list report" and a singleton root with one child);
  client-dependent tables only; an IAM app of type *Business Configurations* in a business catalog with
  the BO's authorization object; the user needs catalog `SAP_CORE_BC_BCT_MBC_PC` (role template
  `SAP_BR_BPC_EXPERT`). "Display Change Logs" appears when table logging is active for at least one
  table and the app *Business Configuration Change Logs* is set up (ADT or API `mbc_cp_api`).

### 12.2 Dynamic EML and generic write logic
- `CL_ABAP_BEHVDESCR` is not allowed. An action input type **rebuilt** with RTTI (same components), or
  a table built with RTTI around the line type, makes `MODIFY ENTITIES OPERATIONS` crash with
  `SYSTEM_CORE_DUMPED` (signal 11, work process ended, HTTP 500): the runtime checks the identity of the
  derived type. Always get the real derived table type: `DATA sample TYPE TABLE FOR ACTION IMPORT
  bdef\Entity~Action` or `cl_abap_typedescr=>describe_by_name(
  '\BDEF=<root>\ENTITY=<entity>\ACTION=<ACTION>\TYPE=IMPORTING' )` (line: `…\LINE`; name pattern
  observed, not documented). Then `CREATE DATA ref LIKE sample` / `TYPE HANDLE` and fill fields with
  `ASSIGN COMPONENT` (`%CID` (`ABP_BEHV_CID`) and `%PARAM`). **Confirmed.**
- Result type of an action: `\BDEF=<root>\ENTITY=<entity>\ACTION=<ACTION>\TYPE=RETURNING` (table),
  `…\TYPE=RETURNING\LINE` (line). `\TYPE=RESULT` does not exist (silently nothing).
  `cl_abap_tabledescr=>get_bdef_derived_type( p_entity p_kind =
  abp_bdef_derived_type-action_function_result p_sub_name )` returns the real name. **Confirmed.**
- `describe_by_name` with an unknown name raises the classic exception `TYPE_NOT_FOUND`, not a `CX_`
  class; `CATCH cx_root` does not catch it (dump `RAISE_EXCEPTION`). Call it with `EXCEPTIONS
  type_not_found = 1` and check `sy-subrc`. **Confirmed.**
- `entity_name` in dynamic `MODIFY` / `READ` needs the **CDS entity name**, not the BDEF alias
  (`CX_ABAP_BEHVDESCR` "'<alias>' is not an entity"), although derived action types resolve with both.
  **Confirmed.**
- `%cid` must be unique per `MODIFY` statement (`RAISE_SHORTDUMP` from `CL_RAP_BHV_CID_REGISTRY`:
  "Content ID 'C0' is not unique"). Do not build it from `sy-tabix` in a handler (it is 0 there); count
  (`|C{ lines( creates ) + 1 }|`). A test with one new row per call does not reveal this; test pages with
  several new rows. **Confirmed.**
- The dynamic form has no `PRIVILEGED`. Global authorization applies dynamically too; the reason is in
  `%FAIL-CAUSE`. The first calls of a session take seconds (setup), then about 0.02 s per 1,000 rows.
  **Confirmed.**
- `<tgt> = <src>` through `ASSIGN COMPONENT` converts `p` to `abap.dec`, `d` to `abap.datn` and
  `utclong` to `utclong` correctly. **Confirmed.**
- `COMMIT ENTITIES.` and `COMMIT ENTITIES RESPONSES FAILED f REPORTED r.` (tables
  `ABP_BEHV_RESPONSE_TAB`) save generically; `failed` has one entry per affected entity with
  `root_name`, `entity_name`, `entries` (reference to the table). If one BO fails at save, the whole
  transaction is discarded, including other BOs' changes. **Confirmed.**
- **Generic write logic in a global helper class** (not the behavior pool): the handler declares empty
  tables of the entity (`TABLE FOR CREATE` / `UPDATE` / `READ IMPORT` / `READ RESULT`) and passes them
  with `REF #( … )`. The class may use `MODIFY / READ ENTITIES IN LOCAL MODE OPERATIONS op_tab …` without
  `BEHAVIOR_INTERNAL_ACCESS` and without warning (the documentation allows `IN LOCAL MODE` for classes
  the BO's implementation calls; a call from elsewhere or for another BO dumps). Pattern: keys from
  `%KEY` (12.3); existing data per page with **one** `READ ENTITIES IN LOCAL MODE OPERATIONS` (op
  `op-r-read`, references for `instances` / `results`, `%key` per row, `%control` on for all fields; it
  also sees the transaction buffer); compare field by field through RTTI and set `%control` only for
  changed fields; response tables `ABP_BEHV_RESPONSE_TAB`. Build the `%control` template once; compare
  whole rows first (faster than `ASSIGN COMPONENT` per field). About 15 to 30 % slower than a written-out
  handler. **Confirmed.**
- **Children in a deep parameter:** an abstract entity with `composition of many` plus an abstract BDEF
  types `static action X deep parameter <abstract BDEF>`. The abstract BDEF has `abstract; strict ( 2 );
  with hierarchy;`, `association _Child;` on the root, `association _Root;` on the child, and `field (
  suppress )` for the parent key. The derived type has `%CID` and `%PARAM` with the root fields and a
  nested child table, but no `%CONTROL`, and the parent key is missing in the child. Create new roots
  with their children in **one** `MODIFY` (`%cid_ref`). A duplicate child key is not an error (the first
  one silently wins): check it yourself. Write the handler set-based (one `MODIFY` per kind of change):
  1,000 roots with 3,000 children took 0.65 s instead of 20 s with a handler call per root. One
  validation error of a child discards the whole save; after a failed save, `ROLLBACK ENTITIES`.
  **Confirmed.**
- A static action for clean-up (mark or physically delete outdated records) through the generic path:
  1,000 records took 0.8 s to mark and 0.3 s to delete. A dynamic `WHERE` in the `SELECT` raises ATC
  finding 1118 (section 10). **Confirmed.**
- `CREATE OBJECT ref TYPE (name)` with `ref` typed by an interface works for classes in the same or
  another package of the same software component; a missing class or interface raises the catchable
  `CX_SY_CREATE_OBJECT_ERROR`. Across software components not checked. **Confirmed.**
- `describe_by_data` of a reference variable describes the reference; the referenced interface name
  comes from `CAST cl_abap_refdescr( … )->get_referenced_type( )->get_relative_name( )`. **Confirmed.**
- **EML in a loop:** the ABAP keyword documentation for `MODIFY` and `READ`: "ABAP EML statements should
  not be used in loops", because a loop can cause many single database accesses. Read with one
  statement, change with one bundled modify request. **Documented.**
- **Bundled reads:** the long form `READ ENTITIES OF <BO> ENTITY … ENTITY …` reads several entities of
  one BO; `READ ENTITIES OPERATIONS` collects reads for several BOs (`ABP_BEHV_RETRIEVALS_TAB`).
  **Documented.**
- **Limits of one `MODIFY ENTITIES`:** the same operation for the same entity once per statement; the
  same entity may appear with different operations. Independent requests have no fixed processing
  order; dependent ones (`%cid`, `%cid_ref`, create by association) do. Force an order of independent
  requests with separate statements. **Documented.**
- **Contract checks "Duplicates in ABAP EML request" and "Unnecessary or ambiguous requests":**
  `UPDATE`, `DELETE` and `EXECUTE` must not contain the same instance twice; an `UPDATE` needs at least one
  changed non-key field. **Documented.**
- **Responses are per instance:** `FAILED`, `MAPPED` and `REPORTED` are deep structures with one table
  per entity, so a bundled call still tells which instance failed. Not verified: whether one failed
  instance stops the others of the same statement, and how `COMMIT ENTITIES` behaves after partial
  failures. **Documented.**
- Sources for the documented EML entries: ABAP keyword documentation (ABAP Cloud) topics
  `ABAPMODIFY_ENTITY_ENTITIES`, `ABAPREAD_ENTITY_ENTITIES`, `ABAPREAD_ENTITIES_LONG`,
  `ABAPREAD_ENTITIES_OPERATIONS`, `ABAPMODIFY_ENTITIES_LONG`, `ABAPRAP_IMPL_RULES`, `ABAPEML_RESPONSES`.

### 12.3 Keys and types of a BO at runtime
- Key fields: RTTI on `\BDEF=<root>\ENTITY=<entity>\TYPE=%KEY` (`describe_by_name`). Components are the
  key fields in declaration order; in a child node, root and child keys. Resolves with the CDS name and
  the BDEF alias. Static key line: `\BDEF=…\ENTITY=<CDS name>\TYPE=KEY\LINE` (table: `…\TYPE=KEY`).
  **Confirmed.**
- `TABLE FOR CREATE (name)` and `TABLE FOR READ IMPORT (name)` with a dynamic name are not allowed.
  `cl_abap_tabledescr=>get_bdef_derived_type( p_entity p_kind )` returns the derived types (kinds
  include `create`, `read_import`, `read_result`, `update`; enumeration `abp_bdef_derived_type`) with all
  keys and includes. A type rebuilt with `cl_abap_structdescr=>create` makes the framework dump. The
  result line needs the named includes `%DATA` and `%PKY`, the request table a secondary key `ENTITY`.
  Then `CREATE DATA … TYPE HANDLE` and fill fields and `%control` by component name. `\TYPE=%CREATE` does
  not exist; `%KEY`, `%PKY`, `%TKY`, `%DATA`, `%CONTROL` do. Outside the BO only what the BDEF releases
  is available. **Confirmed.**
- `key` is allowed in `DEFINE ABSTRACT ENTITY` (key elements first) and readable through XCO
  (`xco_cp_cds=>abstract_entity( name )->fields->all`, `->field( n )->content( )->get_key_indicator( )`).
  XCO knows **no table entities** (factories: `entity`, `view`, `view_entity`, `projection_view`,
  `abstract_entity`, `custom_entity`, `table_function`); `view_entity( )` on a table entity dumped.
  **Confirmed.**
- `%PARAM` in an action's import type has the absolute name `\TYPE=<abstract entity>`, so the parameter
  type can be derived from the action. An action parameter may only be an abstract entity or a DDIC
  type; `$self` is not allowed in `strict` mode. **Documented.**

### 12.4 Application jobs and application log
- A job class implements `IF_APJ_RT_RUN` (public attributes `c` / `i` as parameters, names at most 8
  characters); schedule with `cl_apj_rt_api=>schedule_job`. The job runs under the scheduling user;
  ABAP SQL and EML (`COMMIT ENTITIES`) work normally. With `iv_username` the executing user's
  authorizations apply. The job owner needs the job's start app; a business user without an identity
  provider entry can be the owner. Without `iv_with_message_table`, a rejected `schedule_job` raises an
  exception without text; with it, the reason arrives (`APJ_RT 106`). **Confirmed.**
- A periodic job gets a **new job count after every run**; only the job name stays. `cancel_job` with a
  stored count fails ("Job is not running"). Cancel through the name: `find_jobs_with_jce` returns all
  instances, finished ones included; instances with status `S` (scheduled) can be cancelled, the running
  one is not affected. A finished one-time job is not in that list; read it with `get_job_status(
  jobname jobcount )` (`F` finished, `A` aborted, `S` scheduled). **Confirmed.**
- If `IF_APJ_RT_RUN~EXECUTE` ends normally, the job is `F` even when the run failed in business terms.
  An uncaught `CX_APJ_RT_CONTENT` sets `A` (message through `IF_T100_DYN_MSG`). An exception does not
  stop the series of a periodic job. **Confirmed.**
- Application log: `cl_bali_header_setter=>create` requires `balobj_d` and `balsubobj` (constants `c
  LENGTH 10` with `CONV #( … )`). A free text entry has at most 200 characters; split longer texts.
  `cl_bali_log_db->save_log( … assign_to_current_appl_job = abap_true )` works in a job. Display in the
  standard apps not checked. **Confirmed** (in part).
- Reading a log from the database (`cl_bali_log_db->load_log`, `load_logs_via_filter`, also before
  `delete_log`) checks `S_APPL_LOG` (`ALG_OBJECT`, `ALG_SUBOBJ`, `ACTVT 03`; SAP Help *Read Application
  Logs from the Database*). Without it: "You are not authorized to display the specified log". Writing
  (`save_log`) works without it. A HARMLESS unit test that saves without commit can check the saved
  instance, not the read-back from the database. **Confirmed.**
- A job parameter field with a limited length **silently** cuts longer values set by a program (a 255
  character field kept 36 of 1,000 keys). **Confirmed.**

### 12.5 S/4HANA product API (`API_PRODUCT` through the OData V4 client)
- Server-side paging with 100 rows (140 to 230 ms per page, almost independent of page size). `$count`
  matches the number of rows. Product numbers have up to 40 characters: a shorter target key creates
  collisions. **Confirmed.**
- **Delta:** no `ChangeTracking` annotation, no delta link through `track_changes`. The filter
  `LastChangeDateTime ge <point in time>` works (`Edm.DateTimeOffset`, precision 7, values in seconds).
  It is set on creation, change, deletion flag (the row stays in the API) and change of the short text,
  and is visible in the filter about 13 seconds after the change. `LastChangeDateTime` is UTC;
  `LastChangeTime` / `LastChangeDate` are ERP local time (the date can differ by a day). Not measured:
  other dependent data (sales, plants), overlap with long ERP transactions. A filter never finds
  physically deleted records; only a full reconciliation does. **Confirmed.**

### 12.6 Tests
- A `HARMLESS` unit test must never reach a real commit: `COMMIT ENTITIES` in tested code writes to the
  database even in a unit test. Persistence cases go into a console run with clean-up. `COMMIT ENTITIES
  IN SIMULATION MODE` runs on-save validations and determinations without a database change (then
  `ROLLBACK ENTITIES`); for a create followed by an update it reports a record several times in
  `failed`. **Confirmed.**
- `cl_cds_test_environment=>create( i_for_entity = … )` on a table entity: `CX_CDS_FAILURE` "Testing of a
  CDS Table Entity is not supported". Test table entity data against the database or through a
  decoupling view. **Confirmed.**
- Authorization test double `CL_AUNIT_AUTHORITY_CHECK`: `restrict_authorizations_to` requires that the
  user holds the authorization ("User assigned with more authorizations than available for the user");
  only restricting works. **Confirmed.**
- After a failed `COMMIT ENTITIES` / `MODIFY` with `FAILED`, `ROLLBACK ENTITIES` must follow; otherwise
  the next classic `COMMIT WORK` of the session stops with `CX_ABAP_BEHV_COMMIT_FAILED`. **Confirmed.**
- Two `UPDATE`s with the same key in one `MODIFY ENTITIES` are a contract violation that cannot be caught
  (`BEHAVIOR_CONTRACT_VIOLATION`, `CC/C:DUPLICATE_UPDATE`; with `strict` also `DUPLICATE_DELETE` /
  `DUPLICATE_EXECUTE`). Two `CREATE`s with the same key: `FAILED` / `REPORTED` "The key value is already
  in use". **Confirmed.**
- `field ( mandatory : create )` on an externally assigned key does not prevent an initial key; write a
  validation. A `validation … on save` with `failed` for one record discards the **whole** LUW; to let
  single records through, remove the record from `REPORTED` (`%tky`) and save again, or go row by row.
  **Confirmed.**
- The first run after activating a class or test method sometimes fails (`DYN_CALL_METH_NOT_FOUND`,
  "connection closed", abort without message) or runs the old version. Repeat once; count only the
  second run. **Observed.**
- A plain `COMMIT WORK` with pending `failed` entries in the RAP buffer ends in the uncatchable short dump
  `CX_ABAP_BEHV_COMMIT_FAILED`, and console output is lost with the dump. In tests, finish every change
  with `COMMIT ENTITIES RESPONSE OF <bdef> FAILED … REPORTED …` (typed, one table per entity, cause in
  `%fail-cause`, messages in `%msg`, `sy-subrc <> 0` on failure) and `ROLLBACK ENTITIES` on error. Store
  diagnostic values in a class attribute first. Do not use the generic `COMMIT ENTITIES RESPONSES …` with
  a loop over components: it returns `ABP_BEHV_RESPONSE_TAB` tables, the loop finds nothing, and a
  rejected validation goes unnoticed. **Confirmed.**
- A BO `DELETE` of an instance that does not exist ends at save in short dump `CX_CSP_ACT_INTERNAL`
  ("SQL operation 'DELETE' returned unexpected sy-subrc '4'", update task). In tests check existence
  first, or clean up test data with SQL. **Observed.**
- EML `UPDATE` on the active instance of a draft BO (without a draft) saves, also for a row inserted with
  SQL; `CREATE` with `%is_draft` off creates an active instance directly; the framework sets
  `LastChangedBy` / `LastChangedAt`. **Confirmed.**
- Method names, test methods included, have at most 30 characters. **Confirmed.**
- One key per test case when SQL and EML work on the same table in one session: SQL insert, change and
  delete interfere with EML on the same key (buffer, locks, draft administration). A record created with
  SQL must be valid for the BO's validations: if an action saves something on an invalid record, the
  `validation … on save` discards the change without a message in the call's response. **Confirmed.**
- An action that changes data through `MODIFY … UPDATE` must pass on `FAILED` and `REPORTED` of the inner
  `MODIFY` as its own `failed` / `reported`; otherwise a rejected change counts as success. In local mode
  `readonly` fields can be set. An action with `result [1] $self` runs on the active instance and on the
  draft (`%is_draft`). **Confirmed.**
- `create by \_Association` on a **draft**: the parent (`%tky-%is_draft = mk-on`) and **every row in
  `%target`** (`%is_draft = mk-on`) need `%is_draft`. Otherwise short dump
  `BEHAVIOR_CONTRACT_VIOLATION` / `CX_ABAP_BEHV_RUNTIME_ERROR` "Illegal mixture of ACTIVE and DRAFT (in a
  %TARGET table of a CBA activity)" in `CL_ABAP_BEHV_JOB_BASE=>DISENTANGLE`. Like `Discard`, `Prepare`
  takes `%key-<key>` instead of `%tky`. **Confirmed.**

### 12.7 ABAP language traps
- `COMMIT ENTITIES RESPONSES FAILED DATA(x) REPORTED DATA(y)` returns flat generic tables (no
  `x-<alias>`) that a loop over components cannot read. `COMMIT ENTITIES RESPONSE OF <bdef> FAILED
  DATA(x) REPORTED DATA(y)` returns one named component per entity, like `READ` / `MODIFY ENTITIES`.
  **Confirmed.**
- A variable declared inline with `FOR <var> IN <itab> ( … )` is valid in the whole method; the same
  name in a later `LOOP AT … INTO DATA(<var>)` collides ("was already declared"). **Confirmed.**
- A field symbol created inline after `ASSIGN ref->*` is fully generic (no `lines( )`, no index access);
  declare `FIELD-SYMBOLS <x> TYPE STANDARD TABLE` first. **Confirmed.**
- `SELECT SINGLE <one column> … INTO @DATA(x)` returns an elementary field, not a structure (`x-column`
  unknown); read into a declared structure (`INTO CORRESPONDING FIELDS OF @struct`). **Confirmed.**
- `inner` is a keyword: a named parameter `inner` in a `NEW` call is a syntax error (`")" was expected,
  not "INNER"`). A method parameter called `value` cannot be addressed in the body ("The field VALUE is
  unknown"). Choose other names. **Confirmed.**
- `VALUE REF TO <class>( )` is not an expression form (declare `DATA x TYPE REF TO …`). `comp-name` from
  RTTI has type `ABAP_COMPNAME` and does not fit a `STRING` parameter (declare it `CSEQUENCE`). `utclong`
  constants with `VALUE '2025-01-01 08:00:00'` are allowed. `RAISE SHORTDUMP` with an exception class is
  allowed in ABAP Cloud. **Confirmed.**
