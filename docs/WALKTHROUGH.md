# Five-minute Demo

1. Open the campus switcher and ask a North Campus fee question; show the cited answer and latency.
2. Repeat the question; show `CACHE_HIT` and the faster response.
3. Switch to South Campus and ask the fee question; show the South price and source.
4. Ask for an attendance waiver; show refusal, policy links and restricted ticket.
5. Ask for the 2025 transport pass; show the expired-outdated route and ticket.
6. Use the Bump fees button or API upsert; show North fee v2 and cache invalidation. Repeat and show v2 result.
7. Toggle LLM outage; show verified links. Toggle retrieval outage; show static FAQ fallback.
8. Simulate routing failure or stop the worker; show queued/retry/DLQ behavior in Queue & Audit.
9. Record the live-twist response plan.

Email, WhatsApp and web-form intake are future adapters over `/query`; they are not implemented.

## Document gateway twist
1. Switch to IIT Hyderabad.
2. Import a TXT/PDF/DOCX file or approved IIT Hyderabad URL.
3. Show the extracted DRAFT and source metadata.
4. Publish it explicitly and ask a matching question.
5. Show the source URL/filename in the citation and audit log.

## IIT Hyderabad-only demo
1. Open IIT Hyderabad in the sidebar.
2. Ask a scholarship, hostel, transport or certificate question.
3. Show citations and source URLs.
4. Switch to no other campus because only IIT Hyderabad is configured.
