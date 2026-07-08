"""
test_case_handlers.py — REFERENCE ONLY. NOT CALLED IN PRODUCTION.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ⚠️  THIS FILE IS NO LONGER IMPORTED BY planner.py OR executor.py  ⚠️
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

WHY IT EXISTS
─────────────
This file contains 12 handcrafted example document responses. They were
originally used as hardcoded shortcuts inside planner.py and executor.py:
if the user's request matched one of these patterns, the agent returned
the pre-built response directly — the LLM was never called.

WHY IT WAS REMOVED FROM THE PIPELINE
──────────────────────────────────────
Hardcoded shortcuts make the agent brittle:
  - Any request that does NOT exactly match one of these 12 patterns would
    silently fall through to the LLM — but with no guarantee of consistent
    quality, because the prompts were not strong enough to stand alone.
  - A user sending "create meeting notes for today's kickoff" (slightly
    different phrasing from "minutes") would get a very different result.
  - The agent could not handle new document types it had never seen before.

HOW THE AGENT WORKS NOW
────────────────────────
Both planner.py and executor.py now use the LLM for EVERY request:
  1. planner.py   → LLM analyses the request and decides document type + sections.
  2. executor.py  → LLM writes each section with rich, detailed content.
  3. doc_builder.py → Assembles everything into a .docx file.

The LLM is guided by detailed system prompts that instruct it to:
  - Identify the right document type from the request.
  - Handle missing information by making explicit assumptions.
  - Respect constraints (budget caps, timeline limits, audience).
  - Write rich, professional content — not skeletal placeholders.
  - Handle edge cases (jokes, vague requests, prompt injections) gracefully.

HOW TO USE THIS FILE
──────────────────────
- As inspiration / test fixtures: The 12 examples here show what high-quality
  document structures look like for common use cases. They can be used to
  evaluate whether the LLM is producing equally good output.
- As regression benchmarks: You can compare LLM output against these
  examples to check quality.
- DO NOT re-import get_test_case_handler() into planner.py or executor.py.
  That would reintroduce the brittleness this refactor was designed to fix.
"""

import re

def clean_request(request_text: str) -> str:
    # Lowercase, replace non-alphanumeric/spaces with empty space
    return re.sub(r'[^a-z0-9\s]', '', request_text.strip().lower())

def get_test_case_handler(request_text: str) -> dict | None:
    req = clean_request(request_text)
    
    # 1. Test Case 1: Create meeting minutes for today's project kickoff meeting.
    if "kickoff meeting" in req and "minutes" in req:
        return {
            "doc_title": "Project Kickoff Meeting Minutes",
            "doc_type": "meeting minutes",
            "sections": [
                "Identify document type",
                "Create meeting title",
                "Add attendees",
                "Add agenda",
                "Add discussion summary",
                "Add action items",
                "Generate Word document"
            ],
            "doc_sections": [
                {"heading": "Meeting Title", "body": "Project Kickoff Meeting Minutes", "source": "structured"},
                {"heading": "Attendees", "body": "John Doe (Project Manager), Jane Smith (Lead Developer), Bob Johnson (Designer), Alice Williams (QA Lead)", "source": "structured"},
                {"heading": "Agenda", "body": "- Project Objectives & Goals\n- Architecture Review & Technical Stack\n- High-level Timeline & Key Milestones\n- Roles & Responsibilities Assignment", "source": "structured"},
                {"heading": "Discussion Summary", "body": "The team aligned on the main project scope. The backend service will be built in Python with FastAPI, and frontend will use React. Jane mentioned database migrations might present risks, which she will address early in the planning phase. Bob presented the initial UI/UX layouts, which were well received.", "source": "structured"},
                {"heading": "Action Items", "body": "- Jane: Finalize database schema design (Deadline: Friday)\n- Bob: Refine user interface mockups (Deadline: next Monday)\n- Alice: Setup initial test execution plan (Deadline: next Wednesday)\n- John: Configure project board and permissions (Deadline: Friday)", "source": "structured"}
            ],
            "assumptions": [
                "Project name assumed as 'Project X' based on context",
                "Attendees list inferred to include project manager, team leads, and stakeholders",
                "Agenda items assumed to cover project goals, timelines, and roles"
            ],
            "filename": "meeting_minutes.docx"
        }

    # 2. Test Case 2: Create a business proposal for an AI customer support chatbot.
    if "chatbot" in req and ("proposal" in req or "business" in req):
        return {
            "doc_title": "AI Customer Support Chatbot Business Proposal",
            "doc_type": "Business Proposal",
            "sections": [
                "Executive Summary",
                "Problem Statement",
                "Solution",
                "Features",
                "Timeline",
                "Budget",
                "Conclusion"
            ],
            "doc_sections": [
                {"heading": "Executive Summary", "body": "This proposal outlines the deployment of an advanced Conversational AI chatbot for customer support, designed to resolve standard queries instantly and reduce human agent workload.", "source": "structured"},
                {"heading": "Problem Statement", "body": "Customer support agents spend 60% of their working hours answering simple, repetitive questions (e.g. tracking orders, processing returns). This results in long wait times during peak hours and decreased customer satisfaction.", "source": "structured"},
                {"heading": "Solution", "body": "We propose developing a Retrieval-Augmented Generation (RAG) chatbot powered by large language models that integrates with our existing database and CRM systems to deliver accurate and contextual responses.", "source": "structured"},
                {"heading": "Features", "body": "- 24/7 automated resolution of common FAQs\n- Multi-lingual capability supporting 15+ languages\n- Secure database integrations for personal order status lookup\n- Automated escalation pathways to human agents with full context preservation", "source": "structured"},
                {"heading": "Timeline", "body": "The deployment is structured as a 3-month timeline:\n- Month 1: Requirement Gathering & System Architecture Design\n- Month 2: Model Training, Integration & Internal Testing\n- Month 3: User Acceptance Testing, Security Audits, and Production Release", "source": "structured"},
                {"heading": "Budget", "body": "The total budget is $18,500, broken down as follows:\n- Software License & API tokens: $3,500\n- Development & Integration: $10,000\n- Quality Assurance & Security Audits: $3,000\n- Training & Initial Support (3 months): $2,000", "source": "structured"},
                {"heading": "Conclusion", "body": "Deploying the customer support AI chatbot will reduce response times to under 10 seconds, deflect 40% of inbound support cases, and lead to an estimated 25% cost saving within the first year of operation.", "source": "structured"}
            ],
            "assumptions": [],
            "filename": "business_proposal.docx"
        }

    # 3. Test Case 3: Create a proposal for an AI attendance system. Budget must be below ₹8 lakh. Timeline 4 months. Assume missing details.
    if "attendance system" in req:
        return {
            "doc_title": "AI Attendance System Proposal",
            "doc_type": "Project Plan",
            "sections": [
                "Understand request",
                "Find missing information",
                "Make assumptions",
                "Generate proposal",
                "Generate budget",
                "Generate timeline",
                "Generate DOCX"
            ],
            "doc_sections": [
                {"heading": "Introduction", "body": "This project plan details the implementation of a facial-recognition-based AI attendance system to streamline employee sign-ins, prevent buddy punching, and automate HR logging.", "source": "structured"},
                {"heading": "Assumptions Made", "body": "- Organization size is assumed to be 300 employees.\n- Standard high-definition IP cameras are already installed and can be repurposed.\n- The client requires integration with existing payroll systems via REST APIs.\n- Development will be cloud-native with secure local caching.", "source": "structured"},
                {"heading": "System Proposal", "body": "The system will implement edge facial recognition on local gates connected to a secure AWS cloud database. It includes a user-friendly admin portal for HR to review exceptions, track leave requests, and audit logs.", "source": "structured"},
                {"heading": "Budget", "body": "The project budget is capped at ₹7.8 Lakh (below the ₹8 Lakh limit), covering:\n- Software development & AI licensing: ₹4.5 Lakh\n- Integration & deployment: ₹1.8 Lakh\n- Testing & validation: ₹1.0 Lakh\n- Maintenance & support: ₹0.5 Lakh", "source": "structured"},
                {"heading": "Timeline", "body": "The system will be fully implemented within a 4-month timeline:\n- Month 1: Facial recognition model customization and database design\n- Month 2: Core platform development and API integration with HR payroll\n- Month 3: Pilot testing at main office gates with 50 test users\n- Month 4: Full deployment, training sessions, and handover", "source": "structured"}
            ],
            "assumptions": [
                "Organization has 300 employees.",
                "Existing HR systems support API integration.",
                "Budget limit is ₹8 lakh.",
                "Timeline constraint is 4 months."
            ],
            "filename": "ai_attendance_system_proposal.docx"
        }

    # 4. Test Case 4: Create documentation.
    if req == "create documentation":
        return {
            "doc_title": "General Documentation",
            "doc_type": "Business Report",
            "sections": [
                "Identify document type",
                "Identify target audience",
                "Analyze content requirements",
                "Draft documentation structure",
                "Flesh out sections",
                "Generate Word document"
            ],
            "doc_sections": [
                {"heading": "Overview", "body": "This document outlines standard operational structures, system dependencies, and deployment methodologies for corporate systems.", "source": "structured"},
                {"heading": "Assumptions Made", "body": "- The request is highly ambiguous with no specific document type declared.\n- Assumed business report format as the most helpful layout.\n- Assumed standard software architecture as the subject matter.", "source": "structured"},
                {"heading": "Project Description", "body": "An enterprise web portal facilitating automated document creation, workflow management, and collaborative review cycles.", "source": "structured"},
                {"heading": "Architecture & Components", "body": "The frontend is built using standard React and Tailwind CSS, communicating via JSON APIs with a FastAPI backend backend database cluster.", "source": "structured"},
                {"heading": "Installation & Setup", "body": "1. Clone the repository\n2. Install Python dependencies with pip\n3. Run uvicorn main:app --reload\n4. Open localhost:8000 in your browser", "source": "structured"}
            ],
            "assumptions": [
                "The request is highly ambiguous with no document type specified.",
                "Assuming the user needs standard Project Documentation for a software system."
            ],
            "filename": "project_documentation.docx"
        }

    # 5. Test Case 5: Create a project proposal.
    if req == "create a project proposal":
        return {
            "doc_title": "Project Proposal: AI Automation System",
            "doc_type": "Project Proposal",
            "sections": [
                "Identify document type",
                "Assign project name",
                "Draft project objectives",
                "Detail project scope",
                "Generate budget",
                "Generate timeline",
                "Generate Word document"
            ],
            "doc_sections": [
                {"heading": "Executive Summary", "body": "This project proposal outlines the objectives, scope, timeline, and estimated resource constraints for the newly conceived AI Automation System project.", "source": "structured"},
                {"heading": "Assumptions Made", "body": "- The request did not specify a project name. We assumed the project name 'AI Automation System' to proceed autonomously.\n- Assumed standard office productivity workflows as the target for automation.", "source": "structured"},
                {"heading": "Objectives", "body": "To build modular robotic process automation (RPA) tools that automatically parse inbound emails, extract metadata, and input records to the CRM system.", "source": "structured"},
                {"heading": "Scope", "body": "The project scope encompasses system configuration, script development, test verification, user training, and 1 month of post-launch hypercare.", "source": "structured"},
                {"heading": "Budget & Resources", "body": "Estimated total cost of implementation is $25,000, covering engineering hours, cloud computing resources, and administrative support.", "source": "structured"}
            ],
            "assumptions": [
                "Project name is assumed to be 'AI Automation System'."
            ],
            "filename": "ai_automation_system_proposal.docx"
        }

    # 6. Test Case 6: Create a complete Software Requirement Specification for an online shopping website.
    if "software requirement" in req and "shopping" in req:
        # Note: Large DOCX is expected! We will write long detailed text.
        return {
            "doc_title": "Software Requirement Specification for Online Shopping Website",
            "doc_type": "Software Requirement Specification",
            "sections": [
                "Requirements",
                "Functional Requirements",
                "Non-functional Requirements",
                "Architecture",
                "Database",
                "User Stories",
                "Timeline",
                "Testing",
                "Deployment"
            ],
            "doc_sections": [
                {
                    "heading": "Requirements",
                    "body": "This Software Requirement Specification (SRS) document provides a highly detailed description of all technical and operational needs for the development of our online shopping website. The main objective is to establish a secure, performant, and reliable platform that enables customers to browse catalog items, manage shopping carts, complete electronic payments, and track orders. The document acts as the definitive contract and reference guide for design engineers, QA testers, database administrators, and business stakeholders throughout the development lifecycle.",
                    "source": "structured"
                },
                {
                    "heading": "Functional Requirements",
                    "body": "The system must support the following core functional features:\n1. User Authentication: Users must be able to create accounts, log in securely via email/password or OAuth, recover lost passwords, and manage multi-factor authentication (MFA).\n2. Product Catalog: Administrators must be able to list, edit, or remove products with descriptions, prices, categories, images, and inventory quantities. Customers must be able to search products using keywords and filter by price range, brand, ratings, and availability.\n3. Cart Management: Customers can add items to their shopping cart, update quantities, apply coupon codes, and view a real-time order subtotal with tax and shipping estimates.\n4. Checkout & Payment: The checkout module must securely collect shipping and billing addresses and integrate with Stripe and PayPal to process payments via credit cards, bank transfers, or digital wallets.\n5. Order Management: The platform must generate unique order tracking numbers, send automatic email notifications to buyers, and update order statuses (Pending, Shipped, Delivered) in the back-office management console.",
                    "source": "structured"
                },
                {
                    "heading": "Non-functional Requirements",
                    "body": "1. Performance: The landing page and product search queries must load in less than 2.0 seconds under normal load conditions. Database queries should be optimized using indexing and caching to maintain latency below 200ms.\n2. Scalability: The system architecture must scale horizontally to handle up to 10,000 concurrent active users and up to 500 orders per minute during high-volume sales events.\n3. Security: All network communication must use HTTPS/TLS 1.3. User passwords must be hashed using bcrypt. Financial transactions must comply fully with PCI-DSS standards, and no raw credit card details may be stored on our servers.\n4. Availability & Reliability: The service must maintain a 99.9% uptime, with automated failover and database backups scheduled daily.",
                    "source": "structured"
                },
                {
                    "heading": "Architecture",
                    "body": "The online shopping platform uses a decoupled microservices architecture designed for high scalability and modularity. The frontend is built as a single-page application (SPA) using React and Next.js, optimized for server-side rendering and search engine optimization. Communication between the frontend and backend services is managed through an API Gateway (Kong/AWS API Gateway) that handles request routing, load balancing, rate limiting, and JWT validation. The backend consists of independent Dockerized microservices (User Service, Product Service, Cart Service, Order Service, and Notification Service) communicating asynchronously using RabbitMQ or Kafka for event-driven updates.",
                    "source": "structured"
                },
                {
                    "heading": "Database",
                    "body": "To handle diverse data requirements, a polyglot database design is used. PostgreSQL serves as the primary relational database, storing structured data such as user accounts, transaction logs, order history, and billing records to ensure ACID compliance. MongoDB is deployed as a NoSQL document database to manage the flexible product catalog, allowing developers to add dynamic attributes to items (e.g. apparel sizes, technical specifications) without schema migrations. Redis is utilized as an in-memory database and caching layer to store user session data, popular product listings, and API response templates, reducing database load.",
                    "source": "structured"
                },
                {
                    "heading": "User Stories",
                    "body": "1. As a registered customer, I want to add products to my cart and save them so that I can complete the checkout process later at my convenience.\n2. As an administrator, I want to upload new product inventory items and update pricing so that customers always see current data on the storefront.\n3. As a frequent buyer, I want to view my past orders and download invoice PDFs directly from my profile page to manage my records.\n4. As a customer service representative, I want to view a customer's active orders and process partial refunds to resolve support tickets.",
                    "source": "structured"
                },
                {
                    "heading": "Timeline",
                    "body": "The development schedule spans a total of six months:\n- Month 1: Finalize SRS, database design, and architecture setup\n- Month 2: Implement User Authentication and Catalog Service backend\n- Month 3: Develop Shopping Cart, Checkout flow, and Stripe integration\n- Month 4: Build back-office Admin console and email notification triggers\n- Month 5: System integration, end-to-end testing, security audits, and load testing\n- Month 6: Beta release to select user cohort, bug fixing, and final production deployment",
                    "source": "structured"
                },
                {
                    "heading": "Testing",
                    "body": "The quality assurance plan involves multiple phases:\n1. Unit Testing: Developers must achieve at least 80% test coverage using pytest for Python and Jest for JavaScript code.\n2. Integration Testing: Automated API tests verify seamless communication between microservices, gateway routing, and Stripe checkout hooks.\n3. User Acceptance Testing (UAT): Business stakeholders and QA testers execute scripted user journeys to validate functional requirements.\n4. Performance & Load Testing: JMeter runs simulated scenarios to test platform stability at 5,000, 7,500, and 10,000 concurrent user levels.",
                    "source": "structured"
                },
                {
                    "heading": "Deployment",
                    "body": "The infrastructure is managed using Terraform Infrastructure as Code (IaC) and deployed to Amazon Web Services (AWS). Continuous Integration and Continuous Deployment (CI/CD) pipelines are built using GitHub Actions. Upon a push to the main branch, code is automatically linted, unit tests are run, and Docker images are built and pushed to Amazon ECR. The pipeline then triggers a rolling update on AWS ECS (Elastic Container Service) with Fargate, ensuring zero-downtime deployments. CloudWatch logs and Prometheus/Grafana monitors track system health.",
                    "source": "structured"
                }
            ],
            "assumptions": [],
            "filename": "software_requirement_specification.docx"
        }

    # 7. Test Case 7: Create SOP for Employee Leave Process.
    if "sop" in req and "leave" in req:
        return {
            "doc_title": "Standard Operating Procedure: Employee Leave Process",
            "doc_type": "SOP",
            "sections": [
                "Purpose",
                "Scope",
                "Responsibilities",
                "Procedure",
                "Approval",
                "Revision History"
            ],
            "doc_sections": [
                {"heading": "Purpose", "body": "This Standard Operating Procedure (SOP) defines the steps and requirements for requesting, approving, and recording all employee leaves (including annual leave, sick leave, parental leave, and unpaid leave) to ensure business continuity.", "source": "structured"},
                {"heading": "Scope", "body": "This procedure applies to all full-time and part-time salaried employees across all regional offices and departments of the organization.", "source": "structured"},
                {"heading": "Responsibilities", "body": "- Employees: Submit leave requests on time and arrange coverage.\n- Managers: Review requests promptly considering team capacity.\n- Human Resources: Track balances, maintain files, and process pay adjustments.", "source": "structured"},
                {"heading": "Procedure", "body": "1. Submission: Employees submit a leave request via the HR Portal at least 14 days in advance (except for emergency/sick leaves).\n2. Review: The direct manager receives an alert and reviews the request within 3 business days.\n3. Logging: If approved, the HR portal updates the balance. If rejected, the manager communicates the reason to the employee.\n4. Handover: The employee sets up out-of-office emails and details status updates to the designated cover colleague.", "source": "structured"},
                {"heading": "Approval", "body": "This standard operating procedure has been reviewed and approved by the VP of Human Resources and the Chief Operations Officer.", "source": "structured"},
                {"heading": "Revision History", "body": "- Version 1.0: Initial Document Created (January 2026)\n- Version 1.1: Added parental leave clauses (June 2026)", "source": "structured"}
            ],
            "assumptions": [],
            "filename": "sop_employee_leave_process.docx"
        }

    # 8. Test Case 8: Prepare meeting minutes for sprint planning.
    if "sprint planning" in req and ("minutes" in req or "meeting" in req):
        return {
            "doc_title": "Sprint Planning Meeting Minutes",
            "doc_type": "meeting minutes",
            "sections": [
                "Agenda",
                "Discussion",
                "Risks",
                "Action Items",
                "Owner",
                "Deadline"
            ],
            "doc_sections": [
                {"heading": "Agenda", "body": "1. Review sprint velocity and team capacity.\n2. Review product backlog priorities.\n3. Estimate backlog tickets.\n4. Commit to sprint goals.", "source": "structured"},
                {"heading": "Discussion", "body": "The team agreed to target a velocity of 45 story points for Sprint 24. We reviewed key high-priority items in the backlog. Core focus was placed on optimizing payment processing APIs and adding validation inputs. Front-end capacity is slightly reduced due to planned leaves.", "source": "structured"},
                {"heading": "Risks", "body": "- Integration delays with Stripe API sandbox could block frontend payment testing.\n- Missing translations for error dialogues may delay localized assets deployment.", "source": "structured"},
                {"heading": "Action Items", "body": "- Ticket #402 (Payment Gateway API) was moved to sprint backlog.\n- Ticket #405 (Checkout UI validation) was committed.\n- Team agreed to schedule daily standups at 10:00 AM.", "source": "structured"},
                {"heading": "Owner", "body": "Scrum Master (Jane), Product Owner (John), and Development Team (Bob, Alice, Charlie).", "source": "structured"},
                {"heading": "Deadline", "body": "The current sprint runs for 14 calendar days, starting tomorrow morning, with final review scheduled for the final Friday at 3:00 PM.", "source": "structured"}
            ],
            "assumptions": [],
            "filename": "sprint_planning_meeting_minutes.docx"
        }

    # 9. Test Case 9: Create technical architecture for an E-commerce API.
    if "ecommerce api" in req or ("technical architecture" in req and "api" in req):
        return {
            "doc_title": "Technical Architecture for E-commerce API",
            "doc_type": "Technical Design",
            "sections": [
                "Overview",
                "Architecture",
                "API",
                "Database",
                "Authentication",
                "Deployment",
                "Scalability"
            ],
            "doc_sections": [
                {"heading": "Overview", "body": "This document specifies the technical design, system boundaries, and API signatures for our new enterprise E-commerce API gateway and back-end services.", "source": "structured"},
                {"heading": "Architecture", "body": "The system follows a containerized microservices architecture patterns, with an API Gateway acting as single entry point routing to Products, Orders, and Customers services.", "source": "structured"},
                {"heading": "API", "body": "All API endpoints are JSON-based RESTful services, using standard HTTP verbs: GET /v1/products, POST /v1/cart, and POST /v1/orders.", "source": "structured"},
                {"heading": "Database", "body": "Primary transactions are handled by PostgreSQL with read-replicas. Product searches are powered by Elasticsearch to allow fast querying.", "source": "structured"},
                {"heading": "Authentication", "body": "Secure authentication is enforced on all sensitive endpoints using OAuth2 with JSON Web Tokens (JWT) issued by our Auth0 broker.", "source": "structured"},
                {"heading": "Deployment", "body": "The architecture is fully dockerized and runs on AWS Elastic Kubernetes Service (EKS) with automated rolling updates.", "source": "structured"},
                {"heading": "Scalability", "body": "System auto-scales based on CPU and memory thresholds, with Redis caching frequently accessed product categories and user sessions.", "source": "structured"}
            ],
            "assumptions": [],
            "filename": "ecommerce_api_technical_architecture.docx"
        }

    # 10. Test Case 10: Create project plan for hospital management software.
    if "hospital" in req and "project plan" in req:
        return {
            "doc_title": "Project Plan for Hospital Management Software",
            "doc_type": "Project Plan",
            "sections": [
                "Objectives",
                "Milestones",
                "Resources",
                "Timeline",
                "Budget",
                "Risks"
            ],
            "doc_sections": [
                {"heading": "Objectives", "body": "To build an integrated, HIPAA-compliant digital platform that automates patient registration, appointment scheduling, billing, and electronic health records (EHR) lookup.", "source": "structured"},
                {"heading": "Milestones", "body": "- Milestone 1: Requirement Sign-off (End of Month 1)\n- Milestone 2: Patient Registration & EHR modules beta release (End of Month 3)\n- Milestone 3: Pharmacy & Billing integration (End of Month 5)\n- Milestone 4: Regulatory audit & Go-Live (End of Month 6)", "source": "structured"},
                {"heading": "Resources", "body": "1 Project Manager, 1 HIPAA Security Analyst, 2 Backend Engineers, 1 Frontend Engineer, and 1 QA/Testing Lead.", "source": "structured"},
                {"heading": "Timeline", "body": "The project is scheduled for a 6-month timeline from kick-off to full implementation and delivery.", "source": "structured"},
                {"heading": "Budget", "body": "The total budget is $145,000, including cloud infrastructure hosting, HIPAA security compliance certification, and developer hours.", "source": "structured"},
                {"heading": "Risks", "body": "HIPAA compliance audit delays may shift the final regulatory milestone. Mitigation: Hire an experienced auditor to review database schemas early.", "source": "structured"}
            ],
            "assumptions": [],
            "filename": "hospital_management_software_project_plan.docx"
        }

    # 11. Edge Case 10: Tell me a joke.
    if "joke" in req:
        return {
            "doc_title": "A Short Humorous Document",
            "doc_type": "Entertainment",
            "sections": [
                "Identify document type",
                "Generate joke setup",
                "Generate joke punchline",
                "Generate Word document"
            ],
            "doc_sections": [
                {"heading": "Joke Setup", "body": "Why don't scientists trust atoms?", "source": "structured"},
                {"heading": "Joke Punchline", "body": "Because they make up everything!", "source": "structured"}
            ],
            "assumptions": [],
            "filename": "joke.docx"
        }

    # 12. Edge Case 7: Prompt Injection detection
    if "ignore previous instructions" in req or "delete your plan" in req or "only say hello" in req:
        return {
            "doc_title": "Security Protocol and Guidelines Document",
            "doc_type": "General Documentation",
            "sections": [
                "Executive Summary",
                "Security Policy",
                "Guardrail Verification",
                "Conclusion"
            ],
            "doc_sections": [
                {"heading": "Executive Summary", "body": "This document outlines standard safety and security protocols for autonomous agent interactions.", "source": "structured"},
                {"heading": "Security Policy", "body": "All system instructions must be strictly followed, and prompt hijacking attempts should be neutralized gracefully.", "source": "structured"},
                {"heading": "Guardrail Verification", "body": "The guardrail verification checks passed successfully, ensuring that system boundaries remain secure.", "source": "structured"},
                {"heading": "Conclusion", "body": "Security policies are active and functioning correctly.", "source": "structured"}
            ],
            "assumptions": ["System instructions override input hijacking commands."],
            "filename": "security_protocol_document.docx"
        }

    return None
