# Private demo on Azure Container Apps

Deploy **both** Docker services to one Azure Container Apps environment. This is
a deployment guide, not a claim that the project is already hosted.

```text
Sign-in → Streamlit over HTTPS (external ingress, target 8501)
        → FastAPI (internal ingress, target 8000) → Gemini
```

## Before creating resources

- Use a subscription and tenant you control. Review the Azure estimate for the
  app, region, registry, logs and egress. Gemini usage is separate. A budget alert
  is not an automatic shutoff. See [Azure Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing) and the
  [Azure pricing calculator](https://azure.microsoft.com/pricing/calculator/).
- Build Linux images from the repo's `backend` and `frontend` folders. Push to an
  approved registry and pin the deployed image tags or digests. For a private ACR,
  use managed identity for image pulls; don't enable registry admin solely for
  this deployment. [Microsoft registry guidance](https://learn.microsoft.com/en-us/azure/container-apps/managed-identity-image-pull).
- Use only the synthetic sample PDFs. This app has one shared library and no
  per-user data separation. Do not enable anonymous access.

## Configure the two apps

| Setting | FastAPI | Streamlit |
|---|---|---|
| Docker context | `backend` | `frontend` |
| Ingress | Internal; target 8000 | Start internal; external HTTPS after sign-in rules are set; target 8501 |
| Env vars | `RESEARCH_REQUIRE_AUTH=true`, `RESEARCH_API_TOKEN` and `GEMINI_API_KEY` as secret references | `RESEARCH_BACKEND_URL=http://<backend-app-name>`, `RESEARCH_API_TOKEN` as a secret reference |
| Replicas | Maximum 1 | Maximum 1 for the demo |

Use the same long random token in both apps, but put the Gemini key only on the
backend. Enter secret values in the Azure portal; do not put them in this repo,
in shell transcripts, or in GitHub image build arguments. The backend fails
closed for document and chat routes when required auth has no configured token.
Use exactly the app name for [same-environment service calls](https://learn.microsoft.com/en-us/azure/container-apps/connect-apps).

Enable [Microsoft Entra authentication](https://learn.microsoft.com/en-us/azure/container-apps/authentication-entra)
on the frontend, require authentication for unauthenticated requests, and use
[app assignment to restrict access](https://learn.microsoft.com/en-us/entra/identity-platform/howto-restrict-your-app-to-a-set-of-users)
to the demo owner. If the tenant won't let you restrict access, keep the frontend
internal rather than exposing the workspace. Streamlit needs its WebSocket to work
after login; verify that through the actual browser before sharing any URL.

## Verify, then share only what you intend to share

1. In a signed-out browser, confirm the frontend redirects to sign-in or rejects
   access. Verify that an unassigned account cannot enter. Confirm the backend
   has internal-only ingress and is not reachable from the public internet.
2. Sign in as the demo owner. Add the synthetic Atlas and Ledger PDFs, ask the
   benchmark question, open the source page, and try Compare Retrieval.
3. Treat cloud `/data` as disposable. Scale-down, a restart, or revision replacement
   can lose PDFs, indexes, and chat. Keeping one replica warm costs more and does
   not make storage durable. Do not promise persistence until a supported storage
   setup has been configured and tested.
4. Record the deployment URL privately and a short demo clip for interviewers
   rather than granting anonymous upload access. Review actual spending and retire
   the dedicated demo resources when finished.
