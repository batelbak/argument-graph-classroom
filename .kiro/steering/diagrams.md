---
inclusion: manual
---

# Diagrams

Include with `#diagrams` when working on design or documentation. Keep these in sync with code. Editable copies are in `docs/diagrams/`; `python scripts/export_diagrams.py` regenerates them from the Markdown files, so edit the Markdown, not the copy. Mermaid has no native use case or deployment type, so those two use PlantUML.

## UML Use Case

```plantuml
@startuml
left to right direction
actor Facilitator
actor Participant
rectangle DebateBoard {
  usecase "Register / Log in" as UC1
  usecase "Create debate\n(claim, teams)" as UC2
  usecase "Assign participants\nto teams" as UC3
  usecase "Add argument" as UC4
  usecase "Link as support / attack" as UC5
  usecase "Set base weight" as UC6
  usecase "View argument graph" as UC7
  usecase "Compute DF-QuAD result" as UC8
  usecase "View result and explanation" as UC9
  usecase "Close debate" as UC10
  usecase "Browse closed debates" as UC11
}
Facilitator --> UC1
Facilitator --> UC2
Facilitator --> UC3
Facilitator --> UC6
Facilitator --> UC10
Facilitator --> UC7
Facilitator --> UC9
Facilitator --> UC11
Participant --> UC1
Participant --> UC4
Participant --> UC7
Participant --> UC9
Participant --> UC11
UC4 ..> UC5 : <<include>>
UC10 ..> UC8 : <<include>>
UC9 ..> UC8 : <<include>>
@enduml
```

## UML Deployment

```plantuml
@startuml
node "User device" {
  node "Web browser" {
    artifact "HTML pages (Jinja2) + HTMX\n+ Cytoscape.js graph view" as ui
  }
}
node "Application host (single machine or container)" {
  node "Python 3.12 runtime (Uvicorn)" {
    artifact "FastAPI app\n(HTML pages + /api JSON)" as api
    artifact "DF-QuAD engine (module)" as eng
  }
  database "SQLite file" as db
}
node "Developer machine" {
  node "Kiro IDE" {
    artifact "debate-graph MCP server\n(Python, MCP SDK)" as mcp
  }
}
ui --> api : HTTPS (pages, HTMX requests)
api ..> eng : in-process call
api --> db : SQLAlchemy (parameterized SQL)
mcp --> api : /api JSON; tools: get_debate, add_argument,\nget_strength, find_unattacked
@enduml
```

The `debate-graph` MCP server does not access the database. It calls the application JSON API (`/api`), so all business rules (BR-n) are enforced in one place.

## Domain class diagram

Matches the database schema in `.kiro/specs/system-design.md` (section 2). A team is not a separate class: it is the `side` (PRO or CON) of a membership and of an argument (BR-3). The relation and target are attributes of the argument, because each argument has exactly one (BR-7).

```mermaid
classDiagram
  class User {
    id
    display_name
    email
    password_hash
    role: FACILITATOR or PARTICIPANT
  }
  class Debate {
    id
    title
    status: OPEN or CLOSED
    created_at
    closed_at
  }
  class Membership {
    side: PRO or CON
  }
  class Node {
    <<abstract>>
    id
    text
    base_weight
  }
  class CentralClaim {
    base_weight = 0.5
  }
  class Argument {
    side: PRO or CON
    relation: SUPPORT or ATTACK
  }
  class Result {
    winner: PRO or CON or TIE
    claim_strength
    engine_version
    computed_at
  }
  class ResultNode {
    base_weight
    strength
    impact
  }
  User "1" --> "*" Debate : owns
  Debate "1" *-- "*" Membership
  User "1" --> "*" Membership : assigned
  Debate "1" *-- "1" CentralClaim
  Debate "1" *-- "0..200" Argument
  Node <|-- CentralClaim
  Node <|-- Argument
  Argument "*" --> "1" Node : target
  User "1" --> "*" Argument : writes
  Debate "1" --> "0..1" Result
  Result "1" *-- "1..*" ResultNode
  ResultNode "*" --> "1" Node : snapshot of
```
