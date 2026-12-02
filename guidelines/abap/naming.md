# Naming objects, packages and namespaces (ABAP Cloud / RAP)

Object names in the system: namespace, prefix per object type, length budget, case. Names inside
the code (variables, methods, parameters) follow `clean-abap.md`. Its "no abbreviations" applies
there; an object name may need an abbreviation because of a hard length limit (below).

The project `AGENTS.md` fixes the namespace, the package structure and any project suffix. If it
says nothing, propose names by this file and ask before creating objects.

## Sources (in this order)
1. SAP Help, ABAP Cloud: **"Naming Conventions for Development Objects"** (cross-product). Formula
   `[/<namespace>/][<prefix>]_<object name>_[<suffix>]`: a prefix separates kinds of one object
   type that the type itself cannot separate (base view vs. interface view); a suffix separates
   finer variants (protocol version of a service binding).
2. The `/DMO/` reference scenarios (RAP flight reference, feature showcase): official SAP example
   code. The newer scenarios are more consistent than the older ones.
3. The **VDM naming table** of S/4HANA on-premise: has extra prefixes (`A_` remote API view, suffix
   `VH` / `StdVH` for value helps) that the ABAP Cloud page lacks. Secondary source.
4. SAP Help, ABAP Cloud: **"Simple Types"** and **"Enumerated Types"**: prefix `BT_` ("basic type").

SAP is not consistent everywhere (underscore before a letter suffix, `A_` with two meanings). Where
the sources differ, the project decides once and writes it in its `AGENTS.md`.

## Namespace
- **ABAP Cloud:** a CDS entity may reference only objects released by SAP or objects of the **same
  software component and namespace**. `Z*` / `Y*` work, but a **registered namespace** (`/XXXX/`,
  requested once in the SAP Support Portal, bound to the installation; plan lead time) cannot
  collide with SAP or other partners, marks ownership and is required for products and add-ons.
  `$TMP` is throwaway code without a transport.
- One namespace per **target environment** if you deliver to several (BTP ABAP environment,
  S/4HANA Cloud Public Edition developer extensibility, private cloud / on-premise): objects there
  have different release contracts and are not interchangeable.
- **No product or module codes** in object names when a registered namespace already marks the
  owner: they cost characters, and the cut between modules changes. The business name tells
  objects apart, so names must be unique across the whole namespace.
- **Packages:** one structure package per namespace; finer packages below it only when transport,
  authorization or the write allowlist of an AI tool needs the cut (packages are easy to move
  later). Shared reuse objects (simple types, aspects, message classes used by several BOs) get a
  shared package, not the package of the first BO that needed them.

## Length budget (count the namespace and both slashes)
| Object | Max. | Remaining with a 6-character namespace (`/XXXX/`) |
|---|---|---|
| Most repository objects, `/NS/NAME` | 30 | 24 |
| CDS table entity (`DEFINE TABLE ENTITY`) | **25** | 19 |
| Classic DDIC database table (shares the type namespace with CDS entities and data elements) | **16** | 10 |
| Message class | 20 | 14 |
| CDS element, method, test method | 30 | (no namespace) |
| Fixed value of a domain | 10 | |
| `@EndUserText.label` | 40 | |

Compute the budget for the **tightest pattern** the name will appear in (often `LHC_<name>_CREATE`
or `BP_R_<name>TP`), not for the view. A name that does not fit is a naming problem: abbreviate the
business name (readable, PascalCase, no trailing capital letters), keep the same abbreviation in
every object of that BO, and **ask before using it**. Do not switch to another technique (a
classic table instead of a table entity) only because a name is too long.

## Prefix and suffix per object type (RAP)
| Object | Pattern | Example | Note |
|---|---|---|---|
| Base view with the behavior definition | `R_<Name>TP` | `/DMO/R_AgencyTP` | always the first layer |
| Transactional suffix | `TP`, no underscore | | on every view of the transactional chain |
| RAP BO interface | `I_<Name>TP` (`provider contract transactional_interface`) | `/DMO/I_AgencyTP` | only if other BOs or programs need a stable API |
| Consumption projection | `C_<Name>TP` (`transactional_query`) | `/DMO/C_AgencyTP` | only for a requested UI / service |
| Extension include view | `E_<Name>` | `/DMO/E_Agency` | attached to `R_` via `_Extension` |
| Value help view | `I_<Name>VH` / `I_<Name>StdVH`, no underscore | `I_CountryVH` | `@ObjectModel.dataCategory: #VALUE_HELP`; replaces the search help (`SHLP`), which ABAP Cloud does not have |
| Remote API view | `A_<Name>` | | VDM table only |
| Database table / draft table | `A_<NAME>` / `A_<NAME>_D` (or without underscores to fit 16) | `/DMO/A_TRAVEL_D` | `A_` on a table is not the remote API view |
| Behavior definition | = root entity | `/DMO/R_AgencyTP` | ADT takes the name from the root; cannot be changed |
| Behavior pool | `BP_` + view name | `/DMO/BP_R_AGENCYTP` | newer `/DMO/` style keeps layer prefix and suffix |
| Local handler / saver | `LHC_<Name>[_<purpose>]` / `LSC_<Name>` | `LHC_TRAVEL_CREATE` | |
| Metadata extension | = view; more: `_M2`, `_M3` | `/DMO/C_BOOKING_U_M2` | |
| Service definition | `<Name>`; `UI_<Name>` / `API_<Name>` only without planned reuse | `/DMO/UI_TRAVEL_U` | |
| Service binding | definition + `_O2` / `_O4` | `/DMO/UI_TRAVEL_U_O2` | one definition, several bindings |
| CDS simple type / enumerated type | `BT_<Name>` | `/DMO/BT_DiscountPercentage` | |
| Domain and data element | same name for both | `S_CARR_ID` | SAP sets no prefix for them |
| Exception class | `CX_<Name>` | | names the business case |
| Message class | one per functional area | | all user-visible texts come from it (`rap.md`) |
| Custom entity, abstract entity, service consumption model | no SAP rule | | the project defines a prefix (avoid `R_`, which means base view) and writes it down |

The simplified openSAP pattern (interface view directly on the table, behavior on `I_`) has no
base view and no extension point; use the `/DMO/` reference pattern for anything that will live.

## Case
- CDS names are **not case-sensitive** (stored in capitals; object search, transports and `TADIR`
  show capitals). CamelCase is a way of writing, visible where the name appears in source: CDS
  entities, behavior definitions, metadata extensions, simple / enum types, `expose` lines of a
  service definition. Classes, DDIC tables, domains, data elements, bindings and packages are
  lower case in source and capitals elsewhere.
- In ABAP source, write CDS entity names, aliases, elements, actions and determinations exactly as
  in the DDL / BDEF (`ENTITY Travel`, `travel-TravelId`); everything defined in ABAP stays lower
  case. The ADT formatter keeps CamelCase but never creates it.
- Avoid names that **end in capitals** (`…ID`, `…BP`): the boundary to a suffix disappears
  (`R_PartnerBPTP`).

## CDS element names
- **UpperCamelCase** in every CDS entity (view, projection, abstract, table entity): `TravelId`,
  `IsMarkedForDeletion`. Prefer `Id` over `ID` (see above), even though the flight reference writes
  `TravelID`.
- Units written out (`TimeoutSeconds`, not `TimeoutSec`); no generic name for a field with a special
  meaning (`ShippedAt`, not `ChangedAt`).
- Administrative fields with the SAP names: `CreatedBy`, `CreatedAt`, `LocalLastChangedBy`,
  `LocalLastChangedAt`, `LastChangedBy`, `LastChangedAt`.
- Reserved words (`Label`, `Mode`, `Pages`, ...) are not allowed: `RunMode`, `PageCount`.
- In ABAP, the underscore is part of the name (`travel_id` ≠ `TravelId`); RTTI component names are
  the element name in capitals (`TRAVELID`). Generic code (`ASSIGN COMPONENT`) uses that form.
- A table entity has no mapping between CDS and database names, so its elements are the CamelCase
  names too. A classic table below a view uses snake_case and the BDEF `mapping`.

## Enumerations
A code list stored in a RAP BO: domain with fixed values (base type `CHAR(n)`, values ≤ 10
characters) + data element with the same name, because CDS enumerated types cannot be used in
RAP / OData. A CDS enumerated type `BT_<Name>` on the same base type may replace constants in ABAP
code. Codes longer than 10 characters cannot be fixed values: use a plain `abap.char(n)` field and
a value help or message class for the text.
