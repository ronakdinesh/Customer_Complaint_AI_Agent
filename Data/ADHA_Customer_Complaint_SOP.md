---
title: "ADHA Customer Complaint Management SOP"
version: "1.0"
author: "Abu Dhabi Housing Authority - Customer Experience Department"
description: "Standard Operating Procedure for complaint management, routing, and AI interpretation within ADHA."
date: "2025-10-27"
tags: ["ADHA", "Complaint Management", "AI", "LLM", "SOP", "Customer Experience"]
---

# Abu Dhabi Housing Authority  
## Customer Complaint Management SOP  
*(Aligned with ADHA’s Housing Service Operations and Data Model)*

---

### 1. Objective
Ensure every customer complaint logged through ADHA’s systems is accurately recorded, classified, routed, and resolved within defined timelines.  
This SOP supports automation and AI integration while preserving accountability across ADHA’s operational sectors.

---

### 2. Data Schema Reference
Each record in the customer complaint dataset must follow this structure:

| Field | Description |
|--------|-------------|
| **Complaint_Number** | Unique system-generated ID (e.g., CC001) |
| **Customer_Name** | Full name of the complainant |
| **Complaint_Text** | Full description of the issue, as received |
| **Age** | Age of the complainant |
| **Gender** | Gender of the complainant |

This structure enables LLM-based parsing and entity recognition to automatically extract complaint category, tone, and escalation path.

---

### 3. Process Overview
| Stage | Description | Responsible Role |
|--------|-------------|------------------|
| **1. Logging** | Complaint entered via Iskan app, TAMM portal, call center, or walk-in. Data captured in CRM table following schema above. | **Customer Service Officer (Frontline)** |
| **2. Classification** | Complaint analyzed by AI model or analyst to determine issue type and responsible department. | **Complaint Analyst (CRM)** |
| **3. Acknowledgment** | Automatic confirmation sent to customer via SMS or email. | **CRM System / Customer Experience Officer** |
| **4. Routing** | Complaint assigned to relevant ADHA sector based on classification rules. | **CRM Workflow Engine** |
| **5. Investigation** | Responsible sector investigates root cause, verifies data, and provides resolution. | **Resolution Owner (Sector Officer)** |
| **6. Communication** | Final resolution sent to customer and updated in CRM. | **Customer Experience Unit** |
| **7. Closure & Feedback** | Complaint marked as closed. Feedback captured via rating or follow-up survey. | **Quality & Analytics Officer** |

---

### 4. Complaint Classification Logic (for Human and LLM)
**LLM Interpretation Rules:**
```
If Complaint_Text includes ["delay", "waiting", "no update", "under review"] → Category: Delay
If Complaint_Text includes ["rejected", "not eligible", "criteria", "approval"] → Category: Eligibility
If Complaint_Text includes ["cracks", "inspection", "repair", "maintenance"] → Category: Maintenance
If Complaint_Text includes ["system", "app", "update failed", "error"] → Category: System Issue
If Complaint_Text includes ["document", "missing", "upload", "rejection message"] → Category: Document Issue
If Complaint_Text includes ["customer service", "no response", "call center"] → Category: Service Quality
```

**Output Example:**
```
{
 "Complaint_Number": "CC004",
 "Complaint_Category": "Maintenance",
 "Severity": "Routine",
 "Assigned_Department": "Housing Services Sector"
}
```

---

### 5. Department Escalation Matrix (Grounded to ADHA Structure)

| Complaint Category | Description | Primary Department | Escalation Department | Final Authority |
|--------------------|-------------|--------------------|----------------------|----------------|
| **Delay** | Delays in grant or loan approval, or long processing time. | Customer Application Processing Sector | Strategy & Policy Sector | Executive Director – Customer Applications |
| **Eligibility** | Issues with eligibility rejection or unclear criteria. | Strategy & Policy Sector | Legal Affairs Division | Director General |
| **Maintenance** | Structural issues, delayed inspection, or repair needs. | Housing Services Sector | Planning & Projects Sector | Executive Director – Housing Services |
| **System Issue** | Problems with Iskan or TAMM app or integration errors. | IT Department (Organizational Support Sector) | ADHA Digital Transformation Committee | Executive Director – IT |
| **Document Issue** | Missing or incorrect documentation. | Customer Service Center | Data Governance Office | Executive Director – Organizational Support |
| **Service Quality** | Poor communication or response. | Customer Experience Department | HR Department | Director General |
| **Financial / Loan Disbursement** | Delay in payment or exemption status. | Housing Benefits & Loan Sector | Department of Finance Liaison | Executive Director – Housing Benefits |

---

### 6. Roles and Responsibilities (Aligned to ADHA Org Model)

| Role | Department | Responsibilities |
|------|-------------|------------------|
| **Customer Service Officer** | Customer Application Processing Sector | Log complaint, verify details, ensure data completeness. |
| **Complaint Analyst (CRM)** | Customer Experience Department | Classify complaint, assign category, and route case. |
| **Resolution Owner** | Relevant Sector (Loans, Grants, Maintenance) | Conduct root cause analysis, coordinate corrective actions. |
| **Sector Liaison Officer** | Assigned Sector | Coordinate cross-department escalations and SLA tracking. |
| **IT Support Lead** | Organizational Support Sector | Resolve system or data synchronization issues. |
| **Quality & Analytics Officer** | Strategy and Policy Sector | Aggregate complaint data, monitor KPIs, and generate insights. |
| **Legal Affairs Division** | General Director’s Office | Advise on escalated or policy-related complaints. |
| **Director of Customer Experience** | Customer Experience Department | Review escalations, approve final resolutions, and oversee satisfaction KPIs. |

---

### 7. Complaint Resolution Playbook

**Step 1: Intake**
- Receive complaint via digital or in-person channel.  
- Verify Emirates ID and service reference (loan, grant, exemption, etc.).  
- Record in CRM following schema.  
- Assign a Complaint_Number.

**Step 2: Classification**
- AI model tags issue type and sentiment.  
- Complaint Analyst confirms and assigns responsible sector.  
- System logs classification metadata.

**Step 3: Investigation**
- Responsible department validates the complaint.  
- If financial: coordinate with FAB/DOF.  
- If eligibility: check DHP scoring and demographic data.  
- If technical: trigger ticket in Jira.  
- Document findings in Resolution Log.

**Step 4: Resolution**
- Prepare summary in clear, customer-friendly language.  
- Capture corrective actions in CRM.  
- Escalate if SLA breach is predicted.

**Step 5: Communication**
- Resolution sent via SMS/email.  
- Include reference number, decision, and appeal procedure.  
- Track delivery confirmation.

**Step 6: Closure**
- Mark complaint as “Resolved” or “Escalated.”  
- Capture satisfaction rating.  
- Push anonymized text to LLM retraining set for improvement.

---

### 8. Escalation Rules
| Level | Trigger | Escalation Point | Action |
|--------|----------|------------------|--------|
| Level 1 | Routine complaint unresolved after 10 days | Sector Liaison Officer | Extend SLA, notify customer |
| Level 2 | Complex case pending over 30 days | Director of Customer Experience | Review and reassign |
| Level 3 | Critical case with policy or media exposure | Director General | Formal investigation with Legal & Communications |

---

### 9. KPI Framework
- **Resolution within SLA (%):** ≥90%  
- **Average Resolution Time:** ≤14 days  
- **Customer Satisfaction Score:** ≥85%  
- **Repeat Complaints (%):** ≤10%  
- **Escalated Cases:** ≤5% of total complaints  

---

### 10. Governance
- SOP reviewed annually by **Customer Experience Department**.  
- Complaint data shared quarterly with **Strategy and Policy Sector**.  
- LLM models retrained biannually using anonymized complaint text.  
- Audit trail maintained by **Internal Audit Division**.
