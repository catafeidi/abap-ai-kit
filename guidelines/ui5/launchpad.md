# SAP Fiori launchpad content

How an app reaches users. Applies to the ABAP front-end server launchpad. In SAP Build Work Zone
the target mapping comes from the inbounds in the app's `manifest.json`, and catalogs, spaces and
roles are content of the site manager.

## The chain
`app (BSP / repository)` -> **target mapping** (semantic object + action -> app, parameters) ->
**tile** (static or dynamic, points to the semantic object and action) -> **business catalog**
(holds tiles and target mappings: what a user is *allowed* to start) -> **space / page** (what a
user *sees*; replaces the older groups) -> **business role** (PFCG role with the catalogs and
spaces) -> user.

## Rules
- **One intent per app function:** semantic object + action named after the business object and
  what is done (`SalesOrder-display`); reuse a standard SAP semantic object when it exists.
- **Catalogs grant, spaces arrange:** put tiles and target mappings in business catalogs; arrange
  them for users in spaces and pages. Groups only on releases without spaces.
- **Roles are the only assignment** to users; never assign catalogs to users directly.
- **Choose the layer by how the content is delivered:**
  - delivered with a product, an add-on or to several clients: the **configuration layer** (CONF,
    cross-client, workbench transport);
  - specific to one customer client: the **customizing layer** (CUST, client-specific, customizing
    transport).
  Content in CUST overrides CONF for that client. Customers adapting SAP's delivered (CONF) catalogs
  in CUST is normal; for your own content pick one layer per catalog and keep to it.
- **Maintain with the content tools** of your release (launchpad content manager and designer for
  catalogs, the space / page apps for spaces), not by editing tables.
- **Transport every object** (app, catalog, target mapping, space, page, role) in the same release
  path as the app; record in the notes which request carries which object.
- **Test as a user with only the business role**, not as a developer with full authorisation: the
  tile shows, the app starts, the OData service is authorised (PFCG start authorisation for the
  service).

## SAP BTP ABAP environment

The launchpad content is built from repository objects in ADT and from runtime roles; there is no
PFCG, no CONF / CUST layer and no target mapping editor.

### The chain
`fiori deploy` -> **launchpad app descriptor item** (created by the deployment from the inbound in
`manifest.json`: target mapping and tile) -> **IAM app** (type *External App*, with the descriptor
item and the OData service) -> **business catalog** (holds IAM apps) -> **page template** (sections
and tiles) -> **space template** (holds pages) -> **business role template** (holds catalogs; the space
is linked by a separate assignment object) -> **business role** (created from the template in the app
*Maintain Business Roles*, with users and launchpad spaces) -> user.

### Rules and pitfalls
- **A tile on a page is the descriptor item, not a catalog entry:** in the page template add a
  visualization by its *Launchpad App Descriptor Item ID* (and the tile ID inside it).
- **Activate page and space templates after saving** (Ctrl+F3). Saved but inactive templates do not
  show in the launchpad, also after a cache reload; check the inactive objects.
- **A copy of a space template** (made in the space and page apps, for example with a `ZZ_` ID) does
  not follow later changes to the template. Assign the template space to the role where possible, or
  maintain the copy as well.
- **A template locked in someone else's open transport request** can only be changed in that request;
  ADT adds a task of your own to it, and your change is released with theirs. Agree with the owner;
  release the objects it references (for example your page) first or together.
- **Tile texts come from the app's i18n files** (`i18n_<lang>.properties`): every deployed language is
  shown in the user's logon language. The logon language at deployment only sets the original
  language of the descriptor item.
- **Test with two users:** one with the business role (tile shows, app starts, data loads) and one
  without it (no tile). Opening `#<SemanticObject>-<action>` directly checks the role and target
  mapping independently of the space.
