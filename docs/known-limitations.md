# Known Limitations

- This is a competition prototype with simulated agent tokens, mock enterprise tools, and no live enterprise integrations.
- The official competition validation run used the Sentinel **replay** model. Live Gemma evaluation is **NOT VERIFIED** because valid model infrastructure and credentials were unavailable.
- The Sentinel bridge maps all 26 official tool names to registered local capabilities, but several mappings use the closest policy capability. They authorize the request; they do not implement or execute those official operations in the local mock-tool layer.
- App audit logs now have a SHA-256 chain, SQLite checkpoint, and HMAC-protected head keyed by a dedicated audit secret. Sentinel audit uses its own key and HMAC checkpoint. These local controls do not withstand a host administrator or compromised process that can access secrets; production should export checkpoints to a separate append-only service.
- The measured 100-concurrency broker p99 is in the multi-second range. SQLite and synchronous audit persistence have not been validated for production scale.
- Docker build and startup are **NOT VERIFIED** because Docker is unavailable.
- Current npm dependency advisory status is **NOT VERIFIED** because the registry audit endpoint could not be reached.
- Browser evidence verifies the production sign-in screen renders. Authenticated browser interaction and end-to-end browser workflows are **NOT VERIFIED**.
- Git repository history and previously tracked secrets are **NOT VERIFIED** because Git is unavailable in this workspace. Rotate any real credentials that may have been shared or committed in an earlier copy.
- Vite reports one JavaScript bundle chunk above its 500 kB advisory threshold. The build succeeds.
