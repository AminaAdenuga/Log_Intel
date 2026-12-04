"""
Catalogue of industrial document types.

Each type lists:

* ``keywords`` used to suggest the type of an uploaded document
  (words in the heading count three times as much as words elsewhere);
* ``fields`` the extractor looks for. These are suggestions, not a fixed
  template: labelled information found in the document that is not
  listed here is kept as an extra field, and people can add fields
  during review.

Every field has a ``role`` when it feeds one of the searchable columns
shared by all records:

    date       -> document date
    person     -> operator / technician / analyst name
    department -> department, unit, facility or site
    equipment  -> equipment identification

To support a new kind of document, add an entry here. No database
change is needed because document-specific fields are stored as JSON.
"""

from __future__ import annotations

# Field tuple: (key, label, kind, role, synonyms)
# kind: "text" | "longtext" | "date" | "number"


def _f(key, label, kind="text", role=None, synonyms=()):
    return {
        "key": key,
        "label": label,
        "kind": kind,
        "role": role,
        "synonyms": list(synonyms),
    }


DATE_WORDS = ["date", "dated", "day", "report date", "date of report"]
PERSON_WORDS = [
    "name", "operator", "operator name", "operator's name", "prepared by",
    "recorded by", "done by", "completed by", "carried out by", "signed by",
    "submitted by", "reported by", "employee", "staff name",
]
DEPARTMENT_WORDS = [
    "department", "dept", "unit", "section", "area", "plant", "facility",
    "site", "location", "customer", "client", "division", "station",
]
EQUIPMENT_WORDS = [
    "equipment", "equipment id", "equipment no", "equipment number",
    "equipment tag", "tag", "tag no", "asset", "asset no", "asset id",
    "asset number", "machine", "machine no", "machine id", "serial number",
    "serial no", "s/n", "unit no", "equipment name",
]
REMARK_WORDS = ["remarks", "remark", "comments", "comment", "notes", "note"]


DOCUMENT_TYPES: dict[str, dict] = {
    "shift_log": {
        "label": "Shift logbook",
        "description": "Shift log entries: readings, status, observations, handover.",
        "keywords": [
            "shift", "shift log", "logbook", "log book", "day shift",
            "night shift", "morning shift", "afternoon shift", "on duty",
            "shift report", "shift supervisor", "relieved", "operator log",
        ],
        "fields": [
            _f("document_date", "Date", "date", "date", DATE_WORDS),
            _f("shift", "Shift period", synonyms=["shift", "shift period", "shift time", "shift no"]),
            _f("department", "Department or unit", role="department", synonyms=DEPARTMENT_WORDS),
            _f("equipment", "Equipment", role="equipment", synonyms=EQUIPMENT_WORDS),
            _f("person", "Operator", role="person", synonyms=PERSON_WORDS + ["operator on duty", "shift operator", "shift supervisor", "supervisor"]),
            _f("equipment_status", "Equipment status", synonyms=["status", "equipment status", "running status", "condition"]),
            _f("observations", "Observations", "longtext", synonyms=["observations", "observation", "events", "activities"]),
            _f("abnormalities", "Abnormalities", "longtext", synonyms=["abnormalities", "abnormality", "problems", "issues", "faults", "alarms"]),
            _f("handover_notes", "Handover notes", "longtext", synonyms=["handover", "handover notes", "hand over", "hand-over notes", "pending"]),
            _f("remarks", "Remarks", "longtext", synonyms=REMARK_WORDS),
        ],
    },
    "daily_operations": {
        "label": "Daily operational report",
        "description": "Summary of a day's operations at a plant or unit.",
        "keywords": [
            "daily report", "daily operational report", "daily operations",
            "operations report", "daily performance", "plant status",
            "daily summary", "operational report", "daily",
        ],
        "fields": [
            _f("document_date", "Report date", "date", "date", DATE_WORDS),
            _f("department", "Department or facility", role="department", synonyms=DEPARTMENT_WORDS),
            _f("person", "Prepared by", role="person", synonyms=PERSON_WORDS + ["supervisor", "manager"]),
            _f("equipment", "Equipment", role="equipment", synonyms=EQUIPMENT_WORDS),
            _f("summary", "Summary of operations", "longtext", synonyms=["summary", "operations summary", "activities", "operations"]),
            _f("issues", "Issues or delays", "longtext", synonyms=["issues", "delays", "problems", "downtime"]),
            _f("remarks", "Remarks", "longtext", synonyms=REMARK_WORDS),
        ],
    },
    "maintenance": {
        "label": "Maintenance record",
        "description": "Repair, servicing or preventive maintenance carried out on equipment.",
        "keywords": [
            "maintenance", "repair", "repaired", "breakdown", "preventive",
            "corrective", "servicing", "serviced", "replaced", "replacement",
            "technician", "work done", "fault", "overhaul", "lubrication",
            "pm", "maintenance record", "maintenance report", "spare parts",
        ],
        "fields": [
            _f("document_date", "Maintenance date", "date", "date", DATE_WORDS + ["maintenance date", "date of maintenance", "service date", "repair date"]),
            _f("equipment", "Equipment identification", role="equipment", synonyms=EQUIPMENT_WORDS),
            _f("person", "Maintenance operator", role="person", synonyms=PERSON_WORDS + ["technician", "technician name", "maintenance technician", "engineer", "mechanic", "fitter", "electrician", "maintenance by", "serviced by", "repaired by"]),
            _f("department", "Department or area", role="department", synonyms=DEPARTMENT_WORDS),
            _f("problem", "Reported problem", "longtext", synonyms=["problem", "reported problem", "problem reported", "fault", "fault reported", "complaint", "defect", "issue", "breakdown description"]),
            _f("findings", "Inspection findings", "longtext", synonyms=["findings", "inspection findings", "observation", "observations", "diagnosis", "cause", "root cause"]),
            _f("action_taken", "Action taken", "longtext", synonyms=["action taken", "actions taken", "action", "work done", "work carried out", "work performed", "repair done", "corrective action"]),
            _f("parts_replaced", "Replacement parts", "longtext", synonyms=["parts replaced", "replacement parts", "parts used", "spare parts", "spares used", "materials used", "parts"]),
            _f("maintenance_status", "Maintenance status", synonyms=["status", "maintenance status", "job status", "completion status"]),
            _f("downtime", "Downtime", synonyms=["downtime", "down time", "hours lost", "duration"]),
            _f("remarks", "Remarks", "longtext", synonyms=REMARK_WORDS),
        ],
    },
    "inspection": {
        "label": "Equipment inspection sheet",
        "description": "Inspection or checklist of equipment condition.",
        "keywords": [
            "inspection", "inspected", "inspector", "checklist", "check list",
            "condition", "satisfactory", "unsatisfactory", "pass", "fail",
            "visual inspection", "inspection sheet", "inspection report", "ok",
        ],
        "fields": [
            _f("document_date", "Inspection date", "date", "date", DATE_WORDS + ["inspection date", "date of inspection"]),
            _f("equipment", "Equipment identification", role="equipment", synonyms=EQUIPMENT_WORDS),
            _f("person", "Inspector", role="person", synonyms=PERSON_WORDS + ["inspector", "inspected by", "checked by", "inspector name"]),
            _f("department", "Location or area", role="department", synonyms=DEPARTMENT_WORDS),
            _f("inspection_result", "Overall result", synonyms=["result", "overall result", "overall condition", "condition", "status", "outcome"]),
            _f("findings", "Findings", "longtext", synonyms=["findings", "observations", "observation", "defects found", "defects"]),
            _f("recommendations", "Recommendations", "longtext", synonyms=["recommendations", "recommendation", "action required", "actions required", "follow up"]),
            _f("remarks", "Remarks", "longtext", synonyms=REMARK_WORDS),
        ],
    },
    "production": {
        "label": "Production report",
        "description": "Production output, quantities, losses and downtime.",
        "keywords": [
            "production", "produced", "output", "quantity", "batch",
            "tonnes", "tons", "units produced", "yield", "losses", "rejects",
            "throughput", "production report", "target", "actual",
        ],
        "fields": [
            _f("document_date", "Production date", "date", "date", DATE_WORDS + ["production date"]),
            _f("department", "Department", role="department", synonyms=DEPARTMENT_WORDS + ["line", "production line"]),
            _f("person", "Supervisor", role="person", synonyms=PERSON_WORDS + ["supervisor", "shift supervisor", "production supervisor", "foreman"]),
            _f("product", "Product", synonyms=["product", "product name", "material", "grade", "item"]),
            _f("quantity", "Production quantity", synonyms=["quantity", "quantity produced", "production quantity", "output", "total output", "qty", "actual", "produced"]),
            _f("target", "Target quantity", synonyms=["target", "planned", "plan", "target quantity"]),
            _f("operating_period", "Operating period", synonyms=["operating period", "operating hours", "running hours", "period", "shift", "time"]),
            _f("equipment", "Equipment identification", role="equipment", synonyms=EQUIPMENT_WORDS),
            _f("losses", "Recorded losses", "longtext", synonyms=["losses", "loss", "rejects", "waste", "scrap", "downtime"]),
            _f("remarks", "Remarks", "longtext", synonyms=REMARK_WORDS),
        ],
    },
    "laboratory": {
        "label": "Laboratory record",
        "description": "Laboratory test sheet or sample analysis.",
        "keywords": [
            "laboratory", "lab", "sample", "sample id", "analysis", "analyst",
            "test method", "test result", "specification", "ph", "viscosity",
            "density", "moisture", "certificate of analysis", "assay",
            "titration", "ppm", "mg/l", "test report", "astm", "iso",
        ],
        "fields": [
            _f("document_date", "Sample date", "date", "date", DATE_WORDS + ["sample date", "date sampled", "sampling date", "test date", "date of analysis", "analysis date"]),
            _f("sample_id", "Sample identification", synonyms=["sample id", "sample no", "sample number", "sample", "sample ref", "lab no", "lab number", "batch no", "batch number"]),
            _f("test_parameter", "Test parameter", synonyms=["parameter", "test parameter", "test", "analysis", "property", "determination"]),
            _f("measured_value", "Measured value", synonyms=["result", "value", "measured value", "reading", "test result"]),
            _f("unit", "Unit", synonyms=["unit", "units", "uom"]),
            _f("test_method", "Test method", synonyms=["method", "test method", "standard", "procedure"]),
            _f("person", "Analyst", role="person", synonyms=PERSON_WORDS + ["analyst", "analysed by", "analyzed by", "tested by", "chemist", "lab technician"]),
            _f("department", "Laboratory or department", role="department", synonyms=DEPARTMENT_WORDS + ["laboratory", "lab"]),
            _f("equipment", "Instrument or equipment", role="equipment", synonyms=EQUIPMENT_WORDS + ["instrument", "instrument id"]),
            _f("specification", "Specification", synonyms=["specification", "spec", "limit", "limits", "acceptance criteria"]),
            _f("remarks", "Remarks", "longtext", synonyms=REMARK_WORDS + ["conclusion"]),
        ],
    },
    "safety_incident": {
        "label": "Safety or incident report",
        "description": "Accidents, near misses, hazards and safety observations.",
        "keywords": [
            "incident", "accident", "injury", "injured", "near miss", "hazard",
            "safety", "first aid", "root cause", "ppe", "unsafe", "spill",
            "fire", "investigation", "incident report", "witness",
        ],
        "fields": [
            _f("document_date", "Incident date", "date", "date", DATE_WORDS + ["incident date", "date of incident", "date of occurrence"]),
            _f("incident_time", "Time of incident", synonyms=["time", "time of incident", "incident time"]),
            _f("department", "Location", role="department", synonyms=DEPARTMENT_WORDS + ["incident location", "place"]),
            _f("person", "Reported by", role="person", synonyms=PERSON_WORDS + ["reported by", "reporter", "name of reporter"]),
            _f("people_involved", "People involved", synonyms=["persons involved", "people involved", "injured person", "employee involved", "victim", "witness", "witnesses"]),
            _f("incident_type", "Type of incident", synonyms=["type of incident", "incident type", "category", "classification", "type"]),
            _f("equipment", "Equipment involved", role="equipment", synonyms=EQUIPMENT_WORDS + ["equipment involved"]),
            _f("description", "Description", "longtext", synonyms=["description", "description of incident", "what happened", "details", "incident description"]),
            _f("injuries", "Injuries or damage", "longtext", synonyms=["injuries", "injury", "nature of injury", "damage", "damages"]),
            _f("immediate_action", "Immediate action", "longtext", synonyms=["immediate action", "action taken", "first aid given", "response"]),
            _f("root_cause", "Root cause", "longtext", synonyms=["root cause", "cause", "causes", "contributing factors"]),
            _f("corrective_action", "Corrective action", "longtext", synonyms=["corrective action", "corrective actions", "preventive action", "recommendations"]),
        ],
    },
    "monitoring": {
        "label": "Equipment monitoring sheet",
        "description": "Regular readings of equipment parameters (temperatures, pressures, hours).",
        "keywords": [
            "readings", "reading", "performance record", "monitoring",
            "temperature", "pressure", "vibration", "log sheet", "hourly",
            "parameter", "bar", "psi", "°c", "hrs", "running hours",
            "compressor", "pump", "motor", "discharge", "inlet", "outlet",
            "serial number", "amps", "voltage",
        ],
        "fields": [
            _f("document_date", "Date", "date", "date", DATE_WORDS),
            _f("equipment", "Equipment or serial number", role="equipment", synonyms=EQUIPMENT_WORDS),
            _f("equipment_type", "Equipment type", synonyms=["equipment type", "compressor type", "pump type", "type", "model"]),
            _f("department", "Site or customer", role="department", synonyms=DEPARTMENT_WORDS),
            _f("person", "Recorded by", role="person", synonyms=PERSON_WORDS + ["technician", "checked by"]),
            _f("remarks", "Remarks", "longtext", synonyms=REMARK_WORDS),
        ],
    },
    "work_order": {
        "label": "Work order",
        "description": "Request or instruction for a job to be carried out.",
        "keywords": [
            "work order", "wo", "job card", "job number", "job no",
            "requested by", "assigned to", "priority", "permit to work",
            "work request", "job description", "approved by",
        ],
        "fields": [
            _f("work_order_no", "Work order number", synonyms=["work order no", "work order number", "work order", "wo no", "wo number", "wo #", "job no", "job number", "job card no", "request no"]),
            _f("document_date", "Date raised", "date", "date", DATE_WORDS + ["date raised", "request date", "date requested", "issue date"]),
            _f("equipment", "Equipment identification", role="equipment", synonyms=EQUIPMENT_WORDS),
            _f("department", "Department", role="department", synonyms=DEPARTMENT_WORDS),
            _f("requested_by", "Requested by", synonyms=["requested by", "raised by", "originator", "requester"]),
            _f("person", "Assigned to", role="person", synonyms=["assigned to", "technician", "performed by", "executed by", "done by", "completed by"]),
            _f("priority", "Priority", synonyms=["priority", "urgency"]),
            _f("job_description", "Job description", "longtext", synonyms=["job description", "description of work", "work description", "description", "scope", "task"]),
            _f("work_status", "Status", synonyms=["status", "job status", "work status"]),
            _f("completion_date", "Completion date", "date", synonyms=["completion date", "date completed", "finished date"]),
            _f("remarks", "Remarks", "longtext", synonyms=REMARK_WORDS),
        ],
    },
    "handover": {
        "label": "Handover report",
        "description": "Information passed from one shift or person to the next.",
        "keywords": [
            "handover", "hand over", "hand-over", "outgoing", "incoming",
            "taken over", "handed over", "pending tasks", "carry over",
        ],
        "fields": [
            _f("document_date", "Date", "date", "date", DATE_WORDS),
            _f("shift", "Shift", synonyms=["shift", "shift period"]),
            _f("department", "Department or unit", role="department", synonyms=DEPARTMENT_WORDS),
            _f("person", "Handed over by", role="person", synonyms=["outgoing", "outgoing operator", "outgoing shift", "handed over by", "handover by", "from"] + PERSON_WORDS),
            _f("incoming", "Received by", synonyms=["incoming", "incoming operator", "incoming shift", "received by", "taken over by", "to"]),
            _f("equipment", "Equipment", role="equipment", synonyms=EQUIPMENT_WORDS),
            _f("plant_status", "Plant or equipment status", "longtext", synonyms=["plant status", "equipment status", "status", "condition"]),
            _f("pending_tasks", "Pending tasks", "longtext", synonyms=["pending tasks", "pending", "outstanding", "outstanding work", "carry over", "to do"]),
            _f("safety_issues", "Safety issues", "longtext", synonyms=["safety issues", "safety", "hazards", "permits"]),
            _f("remarks", "Remarks", "longtext", synonyms=REMARK_WORDS),
        ],
    },
    "quality": {
        "label": "Quality control record",
        "description": "Quality checks on products, batches or materials.",
        "keywords": [
            "quality", "quality control", "qc", "qa", "quality check",
            "batch", "lot", "specification", "tolerance", "accepted",
            "rejected", "non-conformance", "nonconformance", "defects",
            "conformity", "release",
        ],
        "fields": [
            _f("document_date", "Inspection date", "date", "date", DATE_WORDS + ["inspection date", "check date"]),
            _f("batch_no", "Batch or lot number", synonyms=["batch no", "batch number", "batch", "lot no", "lot number", "lot"]),
            _f("product", "Product", synonyms=["product", "product name", "material", "item", "part"]),
            _f("person", "Inspector", role="person", synonyms=PERSON_WORDS + ["inspector", "qc inspector", "checked by", "inspected by", "qc officer"]),
            _f("department", "Department or line", role="department", synonyms=DEPARTMENT_WORDS + ["line"]),
            _f("parameter_checked", "Parameter checked", synonyms=["parameter", "characteristic", "test", "check"]),
            _f("result", "Result", synonyms=["result", "results", "measured", "measured value", "actual"]),
            _f("specification", "Specification", synonyms=["specification", "spec", "tolerance", "limits"]),
            _f("decision", "Decision", synonyms=["decision", "disposition", "accepted/rejected", "status", "verdict"]),
            _f("equipment", "Equipment", role="equipment", synonyms=EQUIPMENT_WORDS),
            _f("remarks", "Remarks", "longtext", synonyms=REMARK_WORDS),
        ],
    },
    "other": {
        "label": "Other document",
        "description": "Any other industrial document.",
        "keywords": [],
        "fields": [
            _f("document_date", "Date", "date", "date", DATE_WORDS),
            _f("person", "Name", role="person", synonyms=PERSON_WORDS),
            _f("department", "Department or facility", role="department", synonyms=DEPARTMENT_WORDS),
            _f("equipment", "Equipment", role="equipment", synonyms=EQUIPMENT_WORDS),
            _f("subject", "Subject", synonyms=["subject", "title", "reference", "ref"]),
            _f("remarks", "Remarks", "longtext", synonyms=REMARK_WORDS),
        ],
    },
}


TYPE_LABELS = {key: value["label"] for key, value in DOCUMENT_TYPES.items()}


def get_type(type_key: str) -> dict:
    return DOCUMENT_TYPES.get(type_key, DOCUMENT_TYPES["other"])


def type_label(type_key: str | None) -> str:
    if not type_key:
        return "Not set"
    return TYPE_LABELS.get(type_key, type_key.replace("_", " ").title())
