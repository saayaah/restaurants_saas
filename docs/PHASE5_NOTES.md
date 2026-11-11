# Phase 5 notes: kitchen screen and live updates

## Built
- Kitchen screen: three columns (New, Preparing, Ready). Each card shows the table, the order number, items, options and notes. No prices, no phone numbers, no guest identity.
- Kitchen actions: Start preparing (RECEIVED to PREPARING) and Finished preparing (PREPARING to READY), per D-024.
- Owner actions on the same screen: Reject a new order with a required reason (D-022), and Completed (READY to COMPLETED, D-025). Completion is what creates the commission entry in Phase 7.
- Every status change records who made it, their role and the time (OrderStatusHistory and the audit log).
- Transition rules live in one table (ordering/status.py). The server checks them; the screen only shows buttons.
- Live updates over WebSocket: the kitchen screen receives every change at once. If the socket is unavailable, the list refreshes every 15 seconds.
- Guests' session page receives a status update event for their own session. Their screen still refreshes by polling until the session page is switched to the socket.
- The WebSocket authenticates with the first message, so the token never appears in the address bar. Connections from other websites are refused.

## Decisions and deviations (please review)
1. **Live updates use the in-memory channel layer in development.** D-006 says a Postgres-based layer. That layer is a third-party package and I could not verify its name or version from here. Before go-live, choose and verify a Postgres-based channel layer, then set CHANNEL_LAYERS. Until then, live updates work on one development server only.
2. **Kitchen and owner share the same screen.** The owner also sees Reject and Completed. Kitchen staff do not.
3. **Rejection is only possible while RECEIVED**, per D-022. After preparation starts, the order cannot be rejected in the app.
4. **Completed orders leave the kitchen queue.** They remain in the guest's session and in the owner's session view.

## Not in this phase
- Bill request, bill and session closing (Phase 6).
- Commission entries on completion (Phase 7).
- Live updates on the guest's session page (currently polling every 10 seconds).

## Setup change
Dependencies added: `channels` and `daphne`. Run `python -m pip install -r requirements.txt` in the backend folder. `runserver` now serves WebSocket connections through daphne automatically.
