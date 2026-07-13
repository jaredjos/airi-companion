# Third-party notices and release inventory

Status: **pre-release audit, not a complete distribution notice**  
Last reviewed: 13 July 2026

Airi Companion's proprietary licence applies only to material the Airi rights
holder is authorised to license. Third-party software, services, models, and
assets remain subject to their own terms. Before any binary, installer,
container, hosted service, or model bundle is released, create an exact bill of
materials from the release artifact and include every required copyright,
licence, notice, and source-availability item.

## Application code

The Node.js gateway and browser application import no npm packages; they use
Node.js built-ins and browser platform APIs. Node.js itself is an external
prerequisite and has its own [licence and third-party
notices](https://github.com/nodejs/node/blob/main/LICENSE). A distributor that
bundles Node.js, a browser runtime, Chromium/Electron, FFmpeg, CUDA, or an
operating-system component must audit that exact bundle separately.

The current CSS uses system font stacks. The Content Security Policy permits
Google Fonts endpoints, but the reviewed HTML does not request a Google font.
Remove the unused allowlist before release or document any later font files and
their licences.

## Local Chatterbox bridge

The bridge is optional application code, but it imports a separately installed
Python environment. The following versions were observed on the development
machine on 13 July 2026. They are **not** a lockfile and are not proof of what a
future package contains.

| Component | Observed version | Declared licence | Relationship |
| --- | ---: | --- | --- |
| [Chatterbox TTS](https://github.com/resemble-ai/chatterbox) | 0.1.7 | MIT | Direct bridge dependency |
| [Chatterbox Turbo weights/model card](https://huggingface.co/ResembleAI/chatterbox-turbo) | local unpinned files | Model card declares MIT | External model weights; pin revision and preserve the applicable model card/licence |
| [FastAPI](https://github.com/fastapi/fastapi) | 0.139.0 | MIT | Direct bridge dependency |
| [Starlette](https://github.com/Kludex/starlette) | 0.52.1 | BSD-3-Clause | Direct/transitive bridge dependency |
| [Pydantic](https://github.com/pydantic/pydantic) | 2.13.4 | MIT | Direct bridge dependency |
| [Uvicorn](https://github.com/Kludex/uvicorn) | 0.51.0 | BSD-3-Clause | Bridge launcher/runtime |
| [librosa](https://github.com/librosa/librosa) | 0.11.0 | ISC | Direct bridge dependency |
| [NumPy](https://github.com/numpy/numpy) | 1.26.4 | BSD-3-Clause | Direct/transitive bridge dependency |
| [PyTorch](https://github.com/pytorch/pytorch) | 2.6.0+cu124 | BSD-3-Clause plus bundled third-party notices | Direct bridge/model runtime |
| [TorchAudio](https://github.com/pytorch/audio) | 2.6.0+cu124 | BSD-family | Chatterbox dependency |
| [Transformers](https://github.com/huggingface/transformers) | 5.2.0 | Apache-2.0 | Chatterbox dependency |
| [Diffusers](https://github.com/huggingface/diffusers) | 0.29.0 | Apache-2.0 | Chatterbox dependency |
| [Safetensors](https://github.com/huggingface/safetensors) | 0.5.3 | Apache-2.0 | Chatterbox dependency |
| [Hugging Face Hub](https://github.com/huggingface/huggingface_hub) | 1.23.0 | Apache-2.0 | Installed transitive dependency |
| [Resemble PerTh](https://github.com/resemble-ai/perth) | 1.0.1 | MIT | Chatterbox watermarking dependency |
| [s3tokenizer](https://github.com/xingchensong/S3Tokenizer) | 0.3.0 | Apache-2.0 (installed metadata) | Chatterbox dependency |
| [pykakasi](https://github.com/miurahr/pykakasi) | 2.3.0 | GPL-3.0-or-later (installed metadata and COPYING) | Chatterbox-declared dependency; **copyleft review required** |
| [python-soxr / libsoxr](https://pypi.org/project/soxr/) | 1.1.0 | LGPL-2.1-or-later plus bundled subcomponent notices | librosa dependency; **redistribution review required** |

The installed environment also contains many additional transitive packages,
including packages under MIT, BSD, ISC, Apache-2.0, MPL-2.0, PSF, LGPL, and GPL
terms. Do not copy the development virtual environment into a proprietary
release. In particular, the observed GPL `pykakasi` package and LGPL `soxr`
package require a distribution-architecture and compliance decision from
qualified open-source counsel. Keeping Chatterbox as a user-installed,
separately launched optional service may change the analysis, but this document
does not make that legal determination.

Chatterbox states that generated audio contains a PerTh watermark. Do not remove
or misrepresent provenance signals, and confirm any user-facing disclosure and
watermark obligations for the exact release.

## Local language-model runtime

[Ollama's application code is MIT-licensed](https://github.com/ollama/ollama/blob/main/LICENSE),
but every model pulled through Ollama has separate weights, dataset, acceptable
use, attribution, and redistribution terms. The configured `dolphin3:8b` name
does not establish commercial rights. Record the exact model manifest, digest,
upstream model card, base-model lineage, and licence before allowing that model
in a commercial package or hosted service.

The OpenAI-compatible local endpoint is user configurable. Its server and model
are outside this application's licence and must be reviewed independently.

## Cloud services

OpenAI and Google APIs are remote services, not included software. Use is
governed by the customer's account agreement and the then-current provider
terms, policies, supported regions, and model documentation, including:

* [OpenAI Services Agreement](https://openai.com/policies/services-agreement/),
  [service terms](https://openai.com/policies/service-terms/), and [usage
  policies](https://openai.com/policies/usage-policies/);
* [Gemini API Additional Terms](https://ai.google.dev/gemini-api/terms), [Google
  APIs Terms](https://developers.google.com/terms), and [Google Generative AI
  Prohibited Use Policy](https://policies.google.com/terms/generative-ai/use-policy).

Provider access does not grant rights in user inputs, third-party characters,
voices, trademarks, or likenesses. Provider policies can also be narrower than
the local product mode. As of this review, Google's policy expressly prohibits
sexually explicit use; Google must therefore not be marketed or configured as
an "unfiltered NSFW" path.

## Character, image, and voice assets

No commercial clearance is represented for these materials:

* `public/assets/character-reference.webp` is documented as a user-supplied
  reference image. The identity, original artist, source licence, character
  rights, and permission to create and commercialise derivatives have not been
  evidenced in this project.
* The avatar, viseme, gesture, reaction, outfit, and background-related assets
  were generated from that reference. Preserve generation records and the
  provider terms that applied on the generation date, then obtain a written
  chain-of-title opinion. Generation alone does not cure missing rights in the
  input or guarantee exclusivity.
* The configured `girlfriend.wav` preset is machine-local and is not covered by
  this notice. Its recording release, speaker consent, permitted products,
  territories, duration, synthetic-voice rights, publicity/personality rights,
  and revocation/deletion terms must be documented before use.
* User-uploaded voice references and generated conditioning files may be
  personal or biometric data under applicable law. An in-product checkbox is a
  useful confirmation but is not a substitute for auditable consent and a valid
  legal basis.

Names, logos, model names, and service marks belong to their respective owners.
Their appearance here is for identification and does not imply endorsement.

## Required release procedure

Before each release:

1. Build from locked manifests in a clean environment; do not package the
   developer virtual environment or machine-local models.
2. Generate an SBOM for the actual artifact, including native libraries, CUDA
   components, model files, fonts, and media codecs.
3. Scan every dependency and asset for licence, notice, patent, source-offer,
   attribution, and trademark obligations.
4. Copy the complete applicable licence texts and notices into the shipped
   product. This summary is not a substitute for those texts.
5. Record versions, hashes, sources, modifications, and the person who approved
   each component.
6. Re-run legal review whenever a provider policy, model, voice, reference
   image, dependency, distribution format, or target country changes.

See `COMMERCIALIZATION.md` for the release gates that remain open.
