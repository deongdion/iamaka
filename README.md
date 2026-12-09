# iamaka

Generated client for the `akamai` target. It drives a `client` sidecar binary over a pipe.

Runs an Akamai Bot Manager sensor headlessly and carries the session it produces.

> Renamed Python client generated from the `akamai` target of
> [proofofbots/web-re-toolkit](https://github.com/proofofbots/web-re-toolkit) (MIT licensed).
> All of the actual work — running the vendor's own sensor script in a V8 sandbox, the
> TLS/HTTP2 fingerprint, the device profile — happens in that project's sidecar binary (built locally and renamed here to `client.exe`/`client`);
> this package is the thin Python binding to it, renamed and republished here.

## Install

```bash
pip install iamaka
```

The wheel for your platform carries the binary. Set `IAMAKA_BINARY` to an absolute path to run a local build instead.

## Use

```python
from iamaka import AkamaiClient

with AkamaiClient.open() as client:
    result = client.solve({"url": "https://example.com", "rounds": 1})
    print(result)
```

The client owns one session, which owns the mounted realm. Keep it open and reuse it rather than opening one per call.

For asyncio, wrap the calls with `asyncio.to_thread`, or use `iamaka._runtime.aio.AsyncSidecar` and attach with `AkamaiClient.attach`.

## How a run works

`solve` is the whole flow. It loads the page, mounts the page's own sensor script in the sandbox, plays a pointer and key stream into it, reads back the telemetry the script builds, and posts that payload to the collection endpoint the script names. What comes back is the payload it sent, the endpoint it used, and the cookie jar afterwards, `_abck` included.

Every other op runs against the session `solve` opened, so call it first. `request` sends a request of yours through that same jar, transport fingerprint and user agent, which is the point of warming a session at all. `payload` builds another sensor payload without reloading the page, `post` sends one, `cookies` reads the jar, and `page` returns the last HTML with its form fields already parsed.

`discover` is the cheap look: it fetches the page and reports which Akamai pieces it carries, without mounting anything.

## Sessions and cookies

A session is a client. One client holds one jar, one sandbox realm and one transport fingerprint, so keep it open for the whole flow instead of opening one per call. `reset` drops the realm and starts a new one, and `reset` with `cookies` set also empties the jar.

A valid `_abck` is not a guarantee. The edge scores what the payload contains, and a site can also demand the `sec_cpt` proof of work, which `pow` answers, or serve the pixel challenge, which runs automatically unless you turn `pixel` off.

## Profiles

The sensor is fingerprinted against a browser, so the sandbox mounts a captured device profile. Without a workspace on disk the client falls back to the profile built into the binary, which carries a whole browser surface and is served. Capture your own with `wre sandbox capture`, list them with `wre sandbox list`, then name one in `profile`, or set `random_profile` to pick from the library per session. A captured profile carries the canvas the machine renders and the boxes its pages lay out, which the built in one cannot. The transport fingerprint follows the profile's user agent unless `fingerprint` overrides it.

`farble` perturbs what the profile renders, per session, the way a privacy browser does: the canvas comes back a pixel different, the audio render sums a fraction off and text measures on a scale of its own. The device the profile describes does not change. `run.rendered` names what a session rendered, so two of them can be told apart.

## Time

A session takes about two seconds, most of it round trips to the origin. The waits are ceilings on conditions rather than durations: `load_posts_ms` ends when the script's own load posts have been answered, `wait_ms` when the edge has validated the jar and the page has nothing left in flight. `warp` is how much faster the page's clock runs than the wall while those run, which is what keeps a script that reposts every few seconds from costing every one of them.

Warming a session is the expensive part, and `request` on a warm one is a single round trip, so a hundred requests want one session rather than a hundred.

## Configuration

These fields go in the object you pass to `open`. The session keeps them for its whole life.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `page_url` | `Optional[str]` | optional | Page the session warms against when an op does not name one |
| `profile` | `Optional[str]` | optional | Sandbox profile id, from `wre sandbox list` |
| `random_profile` | `bool` | `False` | Pick a captured profile at random |
| `random_machine` | `bool` | `True` | Put every session on a different Mac: the chip, its core count and its memory, picked together so they agree. What the machine renders is left as captured, because two Macs running the same macOS draw the same canvas |
| `proxy` | `Optional[str]` | optional | Proxy url the session and the sandbox both go through, http or socks5 |
| `fingerprint` | `Optional[str]` | optional | Transport fingerprint as profile[:platform], defaults to the sandbox profile's user agent |
| `user_agent` | `Optional[str]` | optional | Overrides the user agent the sandbox profile carries |
| `wait_ms` | `int` | `6000` | Ceiling on the wait after the input stream. It ends as soon as the edge has validated the jar and the page has nothing left in flight, so a session that is believed early pays none of it |
| `init_cost_ms` | `int` | `25` | Clock charge applied when the sensor writes bmak.startTs |
| `friction_ms` | `float` | `0.12` | Virtual cost of one DOM operation |
| `script_rate` | `float` | `0.07` | How much of a script's own run time the page's clock counts. The interpreter is slower than V8, so counting all of it puts the sensor's own timings an order out |
| `behaviour` | `bool` | `True` | Play a pointer, click and key stream into the page |
| `pixel` | `bool` | `True` | Run the pixel challenge client when the page serves one |
| `keep_payloads` | `bool` | `False` | Carry the sensor payload of every post in the answer, for diffing |
| `prelude` | `Optional[str]` | optional | Source run in the realm before the sensor script, for recorders |
| `load_posts_ms` | `float` | `4000.0` | How long to let the script's own load-time posts land before input starts |
| `warp` | `float` | `16.0` | How much faster the page's clock runs than the wall while the session waits. The scripts schedule their posts seconds apart and the edge reads the payload, not the wall, so 1 spends every one of those seconds and 12 spends a twelfth of them |
| `typed` | `str` | `""` | Text typed into the page's first text field. Empty picks a short word from the session seed |
| `live_xhr` | `bool` | `True` | Let the sensor's own requests leave the sandbox, which is what the script does in a browser. Turning it off has the host post what the sandbox builds instead, one payload per round, and the edge reads that differently |
| `wire_pace` | `bool` | `False` | Hold each live request until the wall clock reaches the time the sandbox believes it is. The edge does not read a payload against when it arrives, so this is off by default and a session finishes in the time the work takes rather than the time the page would have spent |
| `rounds` | `int` | `2` | Payloads posted per solve |
| `timeout_ms` | `int` | `90000` | Cap on one http request the session makes |
| `seed` | `Optional[int]` | optional | Seed the behaviour stream and the random source |
| `workers` | `int` | `0` | Threads the proof of work search uses, 0 picks four |
| `max_attempts` | `int` | `5000000` | Highest nonce the proof of work search tries per round |

## Operations

### `client.info(deadline=None)`

What this build is carrying

Takes no arguments.

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `target` | `str` | - |
| `version` | `str` | - |
| `profile` | `str` | Sandbox profile this session mounted |
| `profiles` | `List[str]` | Every profile id the workspace library holds |
| `user_agent` | `str` | - |
| `fingerprint` | `str` | Transport fingerprint, or where it is being derived from |
| `open` | `bool` | Whether a page session is open |

### `client.discover(params, deadline=None)`

Report the Akamai surface of a page without running anything

Server side deadline: 45 s. Pass a shorter one per call to cap it further.

Takes:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `url` | `Optional[str]` | optional | Page to fetch, defaults to page_url from the config |

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `url` | `str` | Url after redirects |
| `status` | `int` | - |
| `protected` | `bool` | Whether the page carries an Akamai sensor |
| `surface` | `Any` | Script urls, the collection endpoint and the challenge page when there is one |
| `cookies` | `Any` | Jar after the fetch, with _abck and sec_cpt broken out |
| `set_cookie` | `List[str]` | Cookie names the navigation response set |

### `client.solve(params, deadline=None)`

Load the page, run its sensor and post what it builds

Server side deadline: 3 min. Pass a shorter one per call to cap it further.

Takes:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `url` | `Optional[str]` | optional | Page to load, defaults to page_url from the config |
| `rounds` | `Optional[int]` | optional | How many payloads to post before returning |
| `wait_ms` | `Optional[int]` | optional | Overrides how long the sensor is left running after load |
| `post` | `Optional[bool]` | optional | Post the payload, on by default |

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `url` | `str` | Page the session loaded |
| `telemetry` | `Optional[str]` | Value for the akamai-bm-telemetry header |
| `payload` | `Optional[str]` | Sensor payload as posted, sensor_data and all |
| `endpoint` | `Optional[str]` | Collection endpoint the script named |
| `posts` | `Any` | One entry per post, with its status and response |
| `cookies` | `Any` | Jar after the run, with _abck and sec_cpt broken out |
| `challenge` | `Any` | Proof of work items and challenge page, when the edge asked for either |
| `run` | `Any` | What the sandbox did: scripts, timers, requests and misses |

### `client.payload(params, deadline=None)`

Build a fresh payload from the session that is already open

Server side deadline: 1 min. Pass a shorter one per call to cap it further.

Takes:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `nudge_ms` | `Optional[int]` | optional | Advance the page clock this far first, so the payload is not a repeat |

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `telemetry` | `Optional[str]` | Value for the akamai-bm-telemetry header |
| `payload` | `Optional[str]` | Sensor payload, ready to post |
| `endpoint` | `Optional[str]` | Collection endpoint the script named |

### `client.post(params, deadline=None)`

Post a payload to the collection endpoint

Server side deadline: 90 s. Pass a shorter one per call to cap it further.

Takes:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `payload` | `Optional[str]` | optional | Payload to send, defaults to a fresh one from the session |
| `endpoint` | `Optional[str]` | optional | Where to send it, defaults to the endpoint the script named |
| `rounds` | `Optional[int]` | optional | Posts to make, one by default |

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `posts` | `Any` | One entry per post, with its status and response |
| `cookies` | `Any` | Jar after the posts |

### `client.request(params, deadline=None)`

Send a request carrying the session this client warmed

Server side deadline: 90 s. Pass a shorter one per call to cap it further.

Takes:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `url` | `str` | required | - |
| `method` | `Optional[str]` | optional | GET by default |
| `headers` | `Optional[Dict[str, str]]` | optional | Added on top of the ones the session already sends |
| `body` | `Optional[str]` | optional | Raw body, which wins over form and json |
| `telemetry` | `Optional[bool]` | optional | Attach a fresh akamai-bm-telemetry header |
| `form` | `Optional[Dict[str, str]]` | optional | Form encode these fields as the body |
| `json` | `Optional[Any]` | optional | Send this as a json body |
| `kind` | `Optional[str]` | optional | form sends it the way the page submits a form, otherwise it goes as an XHR |

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `status` | `int` | - |
| `url` | `str` | Url after redirects |
| `headers` | `Any` | Response headers as name and value pairs, without set-cookie |
| `body` | `str` | - |
| `cookies` | `Any` | Jar after the request |
| `refused` | `bool` | True on 403, 429, an access denied body or a challenge redirect |

### `client.relay(params, deadline=None)`

Relay a request byte for byte through this session's transport and jar

Server side deadline: 90 s. Pass a shorter one per call to cap it further.

Takes:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `url` | `str` | required | - |
| `method` | `Optional[str]` | optional | GET by default |
| `headers` | `Optional[Any]` | optional | Name and value pairs sent verbatim, in this order, with nothing added |
| `body_b64` | `Optional[str]` | optional | Request body, base64 |

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `status` | `int` | - |
| `url` | `str` | Url after redirects |
| `headers` | `Any` | Every response header, set-cookie included |
| `body_b64` | `str` | Response body, base64 |
| `cookies` | `Any` | Jar after the request |

### `client.page(deadline=None)`

The page this session last loaded, with the form fields it declares

Takes no arguments.

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `url` | `str` | - |
| `html` | `str` | - |
| `fields` | `Dict[str, str]` | Every input the page declares, by name, with its value |
| `bytes` | `int` | Size of the html |

### `client.cookies(params, deadline=None)`

What the jar is holding for this session

Takes:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `set` | `Optional[str]` | optional | A Cookie header to seed the jar with before reading it back |

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `header` | `str` | The jar as a Cookie header, ready to send elsewhere |
| `summary` | `Any` | _abck and sec_cpt read out, with the work items they carry |
| `names` | `List[str]` | - |

### `client.pow(params, deadline=None)`

Solve the proof of work the _abck cookie asks for

Server side deadline: 2 min. Pass a shorter one per call to cap it further.

Takes:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `abck` | `Optional[str]` | optional | Cookie to read the work items from, defaults to the session's |
| `challenge` | `Optional[str]` | optional | A single challenge string, id-token-salt-difficulty-delay-slice |
| `start_ts` | `Optional[int]` | optional | Page start timestamp the hash is built from, taken from the open session otherwise |
| `rounds` | `Optional[int]` | optional | Nonces to find, one per slice |

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `challenge` | `Any` | Work item as parsed: id, token, salt, difficulty, delay and slice |
| `prefix` | `str` | String each nonce is appended to |
| `nonces` | `List[str]` | - |
| `attempts` | `List[int]` | Hashes tried per round |
| `elapsed_ms` | `List[int]` | - |
| `answer` | `str` | Formatted answer, what the sec_cpt endpoint expects |

### `client.pixel(deadline=None)`

Run the pixel challenge client in the session that is open

Server side deadline: 1 min. Pass a shorter one per call to cap it further.

Takes no arguments.

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `pixel` | `Any` | What the pixel client sent and what came back, or why it was skipped |

### `client.script(deadline=None)`

Hand back the sensor script this session actually ran

Takes no arguments.

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `url` | `str` | Where the sensor script came from |
| `bytes` | `int` | - |
| `source` | `str` | The exact body the sandbox ran, which the edge varies per fetch |

### `client.eval(params, deadline=None)`

Evaluate an expression inside the sandbox the sensor is running in

Server side deadline: 1 min. Pass a shorter one per call to cap it further.

Takes:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `expression` | `str` | required | JavaScript evaluated in the mounted realm, result serialised as JSON |
| `nudge_ms` | `Optional[int]` | optional | Advance the page clock this far before evaluating |

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `value` | `Any` | What the expression returned |
| `error` | `Optional[str]` | Set instead of value when the expression threw |

### `client.reset(params, deadline=None)`

Drop the sandbox, and the cookies when asked

Takes:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `cookies` | `Optional[bool]` | optional | Empty the jar too, off by default |

Returns:

| Field | Type | Description |
| --- | --- | --- |
| `open` | `bool` | - |

## Deadlines

Every op takes `deadline`, in seconds. Past it the call fails with `iamaka Timeout` and the work stops inside the sidecar.

```python
client.solve({"url": "https://example.com", "rounds": 1}, deadline=180)
```

## Errors

Every failure raises a subclass of `iamaka.IamakaError`: `BadInput`, `Unsupported`, `TargetDrift`, `Blocked`, `Timeout`, `Cancelled`, `ResourceError`, `ProtocolError`, `InternalError`. Catch the class or branch on `error.kind`, never on the message. `error.retryable` says whether repeating the call is worth it.

## Sidecar output and diagnostics

The sidecar logs to its own stderr, which is discarded by default. Pass `stderr="inherit"` to `open`, or set `IAMAKA_STDERR=inherit`, to see it.

A failing call writes a diagnostic report and puts its path in `error.detail["diagnostics"]`. `IAMAKA_DIAG=always` records every call, `IAMAKA_DIAG=off` records none, and `client.diagnose(True)` writes one on demand. Send that file with a bug report.

## Pinned build

- bundle `default`
- binary version `0.1.0`
- schema hash `26bd761bdc493953`

The schema hash is verified when the sidecar starts. A mismatch means this package and the installed binary disagree about the callable surface, and the connect call fails.

## Building the wheels

`build_wheels.sh` copies each binary from `binaries/<triple>` into the package and builds one platform tagged wheel per triple into `dist/`.
