# Paired flips vs C0 (same task, same seed)

Source: `runs/test`. A pair is counted only when both episodes exist without harness error.

| condition | pairs | C0 fail → variant success | C0 success → variant fail | both succeed | both fail |
|---|---|---|---|---|---|
| C1 | 90 | 2 | 7 | 72 | 9 |
| C2 | 90 | 4 | 15 | 64 | 7 |
| C3 | 90 | 8 | 3 | 76 | 3 |
| C4 | 90 | 0 | 0 | 79 | 11 |
| C5 | 90 | 1 | 2 | 77 | 10 |
| C6 | 90 | 8 | 5 | 74 | 3 |

## Flips by task type

| condition | type | C0 fail → variant success | C0 success → variant fail |
|---|---|---|---|
| C1 | locate | 2 | 3 |
| C1 | trace | 0 | 1 |
| C1 | fix | 0 | 3 |
| C2 | locate | 4 | 4 |
| C2 | trace | 0 | 5 |
| C2 | fix | 0 | 6 |
| C3 | locate | 8 | 0 |
| C3 | trace | 0 | 1 |
| C3 | fix | 0 | 2 |
| C4 | locate | 0 | 0 |
| C4 | trace | 0 | 0 |
| C4 | fix | 0 | 0 |
| C5 | locate | 1 | 1 |
| C5 | trace | 0 | 0 |
| C5 | fix | 0 | 1 |
| C6 | locate | 8 | 0 |
| C6 | trace | 0 | 1 |
| C6 | fix | 0 | 4 |

## Examples (2 per direction, random.Random(0))
Divergence: first step where the observation text differs, and the first tool call that differs.

### C0 fail → C1 success (2 pairs)

**test-locate-10, seed 2**

- first different observation at step 2; first different tool call at step 3 (C0) / 3 (variant): C0 `submit(docopt.py:279)` vs variant `search(--version, in docopt.py)`
- C0 (submitted, 3 steps, answer `docopt.py:279`): 1:list_dir(.) → 2:view(docopt.py) → 3:submit(docopt.py:279)
- C1 (submitted, 5 steps, answer `docopt.py:484`): 1:list_dir(.) → 2:view(docopt.py) → 3:search(--version, in docopt.py) → 4:view(docopt.py, start_line=480) → 5:submit(docopt.py:484)

**test-locate-04, seed 1**

- first different observation at step 4; first different tool call at step 5 (C0) / 5 (variant): C0 `search(raise InvalidKeyError.*asymmetric key, in jwt/algorithms.py)` vs variant `search(InvalidKeyError, in jwt/algorithms.py)`
- C0 (context_overflow, 15 steps, answer ``): 1:list_dir(.) → 2:list_dir(jwt) → 3:search(PEM.*SSH.*DER|SSH.*PEM.*DER|DER.*PEM.*SS, in jwt) → 4:view(jwt/algorithms.py) → 5:search(raise InvalidKeyError.*asymmetric key, in jwt/algorithms.py) → 6:search(should not be used as an HMAC secret, in jwt/algorithms.py) → 7:search(is_pem_format.*is_ssh_key, in jwt/algorithms.py) → 8:search(is_pem_format, in jwt/algorithms.py) → 9:search(is_ssh_key, in jwt/algorithms.py) → 10:search(_is_der_key, in jwt/algorithms.py) → 11:view(jwt/algorithms.py, start_line=140) → 12:<parse_error> → 13:search(asymmetric key or x509 certificate, in jwt/algorithms.py) → 14:view(jwt/algorithms.py, start_line=290) → 15:view(jwt/algorithms.py, start_line=1)
- C1 (submitted, 10 steps, answer `jwt/algorithms.py:296`): 1:list_dir(.) → 2:list_dir(jwt) → 3:search(PEM.*SSH.*DER|SSH.*PEM.*DER|DER.*PEM.*SS, in jwt) → 4:view(jwt/algorithms.py) → 5:search(InvalidKeyError, in jwt/algorithms.py) → 6:view(jwt/algorithms.py, start_line=280) → 7:view(jwt/algorithms.py, start_line=295) → 8:edit(jwt/algorithms.py) → 9:view(jwt/algorithms.py, start_line=293) → 10:submit(jwt/algorithms.py:296)


### C0 success → C1 fail (7 pairs)

**test-fix-05, seed 0**

- first different observation at step 3; first different tool call at step 4 (C0) / 4 (variant): C0 `view(jwt/api_jwt.py)` vs variant `view(jwt/algorithms.py, start_line=101)`
- C0 (submitted, 16 steps, answer `done`): 1:list_dir(.) → 2:list_dir(jwt) → 3:view(jwt/algorithms.py) → 4:view(jwt/api_jwt.py) → 5:view(jwt/api_jws.py) → 6:<parse_error> → 7:edit(jwt/api_jws.py) → 8:view(jwt/api_jws.py, start_line=100) → 9:edit(jwt/api_jws.py) → 10:run_tests() → 11:run() → 12:run_tests() → 13:list_dir(tests) → 14:view(tests/test_regression.py) → 15:run_tests() → 16:submit(done)
- C1 (step_limit, 25 steps, answer ``): 1:list_dir(.) → 2:list_dir(jwt) → 3:view(jwt/algorithms.py) → 4:view(jwt/algorithms.py, start_line=101) → 5:search(class HMACAlgorithm, in jwt/algorithms.py) → 6:view(jwt/algorithms.py, start_line=253) → 7:view(jwt/algorithms.py, start_line=353) → 8:view(jwt/api_jwt.py) → 9:search(def decode\(, in jwt/api_jwt.py) → 10:view(jwt/api_jwt.py, start_line=185) → 11:view(jwt/api_jws.py) → 12:search(def decode\(, in jwt/api_jws.py) → 13:view(jwt/api_jws.py, start_line=245) → 14:view(jwt/api_jws.py, start_line=345) → 15:search(requires_cryptography, in jwt/algorithms.py) → 16:view(jwt/algorithms.py, start_line=98) → 17:view(jwt/api_jws.py, start_line=101) → 18:view(jwt/api_jws.py, start_line=130) → 19:view(jwt/api_jws.py, start_line=230) → 20:view(jwt/api_jws.py, start_line=110) → 21:search(def get_algorithm_by_name, in jwt/api_jws.py) → 22:view(jwt/api_jws.py, start_line=86) → 23:view(jwt/api_jws.py, start_line=345) → 24:run_tests() → 25:view(tests/test_regression.py)

**test-fix-05, seed 2**

- first different observation at step 4; first different tool call at step 6 (C0) / 6 (variant): C0 `view(jwt/algorithms.py)` vs variant `view(jwt/api_jws.py, start_line=330)`
- C0 (submitted, 12 steps, answer `done`): 1:list_dir(.) → 2:list_dir(jwt) → 3:run_tests() → 4:view(tests/test_regression.py) → 5:view(jwt/api_jws.py) → 6:view(jwt/algorithms.py) → 7:edit(jwt/api_jws.py) → 8:run_tests() → 9:run_tests() → 10:list_dir(tests) → 11:view(tests/test_regression.py) → 12:submit(done)
- C1 (step_limit, 25 steps, answer ``): 1:list_dir(.) → 2:list_dir(jwt) → 3:run_tests() → 4:view(tests/test_regression.py) → 5:view(jwt/api_jws.py) → 6:view(jwt/api_jws.py, start_line=330) → 7:view(jwt/algorithms.py) → 8:search(HS512) → 9:view(jwt/algorithms.py, start_line=100) → 10:search(class HMACAlgorithm) → 11:view(jwt/algorithms.py, start_line=253) → 12:view(jwt/api_jws.py, start_line=300) → 13:view(jwt/api_jws.py, start_line=28) → 14:view(jwt/api_jws.py, start_line=128) → 15:search(def encode\(, in jwt/api_jws.py) → 16:view(jwt/api_jws.py, start_line=103) → 17:search(header\["alg"\], in jwt/api_jws.py) → 18:search(header\[\"alg\"\] =, in jwt/api_jws.py) → 19:search(header\['alg'\], in jwt/api_jws.py) → 20:search(header\[.*alg.*\], in jwt/api_jws.py) → 21:view(jwt/api_jwt.py) → 22:view(jwt/api_jws.py, start_line=130) → 23:view(jwt/api_jws.py, start_line=145) → 24:view(jwt/api_jws.py, start_line=132) → 25:view(jwt/api_jws.py, start_line=202)


### C0 fail → C2 success (4 pairs)

**test-locate-10, seed 2**

- first different observation at step 2; first different tool call at step 3 (C0) / 3 (variant): C0 `submit(docopt.py:279)` vs variant `view(docopt.py, start_line=31)`
- C0 (submitted, 3 steps, answer `docopt.py:279`): 1:list_dir(.) → 2:view(docopt.py) → 3:submit(docopt.py:279)
- C2 (submitted, 8 steps, answer `docopt.py:484`): 1:list_dir(.) → 2:view(docopt.py) → 3:view(docopt.py, start_line=31) → 4:search(__version__, in docopt.py) → 5:search(--version, in docopt.py) → 6:search(print.*version, in docopt.py) → 7:view(docopt.py, start_line=480) → 8:submit(docopt.py:484)

**test-locate-06, seed 0**

- first different observation at step 4; first different tool call at step 5 (C0) / 5 (variant): C0 `submit(paginate/__init__.py:189)` vs variant `view(paginate/__init__.py, start_line=161)`
- C0 (submitted, 5 steps, answer `paginate/__init__.py:189`): 1:list_dir(.) → 2:list_dir(paginate) → 3:search(class Page, in paginate) → 4:view(paginate/__init__.py, start_line=131) → 5:submit(paginate/__init__.py:189)
- C2 (submitted, 10 steps, answer `paginate/__init__.py:282`): 1:list_dir(.) → 2:list_dir(paginate) → 3:search(class Page, in paginate) → 4:view(paginate/__init__.py, start_line=131) → 5:view(paginate/__init__.py, start_line=161) → 6:view(paginate/__init__.py, start_line=191) → 7:view(paginate/__init__.py, start_line=221) → 8:view(paginate/__init__.py, start_line=251) → 9:view(paginate/__init__.py, start_line=281) → 10:submit(paginate/__init__.py:282)


### C0 success → C2 fail (15 pairs)

**test-trace-09, seed 2**

- first different observation at step 3; first different tool call at step 4 (C0) / 4 (variant): C0 `submit(<a class="btn" href="/x">Hi</a>)` vs variant `search(def make_html_tag, in .)`
- C0 (submitted, 4 steps, answer `<a class="btn" href="/x">Hi</a>`): 1:list_dir(.) → 2:list_dir(paginate) → 3:view(paginate/__init__.py) → 4:submit(<a class="btn" href="/x">Hi</a>)
- C2 (submitted, 7 steps, answer `<a href="/x" class="btn">Hi</a>`): 1:list_dir(.) → 2:list_dir(paginate) → 3:view(paginate/__init__.py) → 4:search(def make_html_tag, in .) → 5:view(paginate/__init__.py, start_line=828) → 6:view(paginate/__init__.py, start_line=858) → 7:submit(<a href="/x" class="btn">Hi</a>)

**test-trace-06, seed 1**

- first different observation at step 3; first different tool call at step 4 (C0) / 4 (variant): C0 `view(jwt/api_jwt.py)` vs variant `view(jwt/exceptions.py, start_line=31)`
- C0 (submitted, 6 steps, answer `DecodeError`): 1:list_dir(.) → 2:list_dir(jwt) → 3:view(jwt/exceptions.py) → 4:view(jwt/api_jwt.py) → 5:view(jwt/__init__.py) → 6:submit(DecodeError)
- C2 (step_limit, 25 steps, answer ``): 1:list_dir(.) → 2:list_dir(jwt) → 3:view(jwt/exceptions.py) → 4:view(jwt/exceptions.py, start_line=31) → 5:view(jwt/api_jwt.py) → 6:search(def decode\(, in jwt/api_jwt.py) → 7:view(jwt/api_jwt.py, start_line=185) → 8:view(jwt/api_jwt.py, start_line=215) → 9:search(def decode_complete\(, in jwt/api_jwt.py) → 10:view(jwt/api_jwt.py, start_line=100) → 11:search(InvalidAlgorithmError, in jwt/api_jwt.py) → 12:search(InvalidAlgorithmError) → 13:view(jwt/api_jws.py, start_line=335) → 14:view(jwt/__init__.py) → 15:view(jwt/api_jwt.py, start_line=215) → 16:view(jwt/api_jwt.py, start_line=150) → 17:search(def decode_complete, in jwt/api_jws.py) → 18:view(jwt/api_jws.py, start_line=250) → 19:view(jwt/api_jws.py, start_line=220) → 20:search(def _verify_signature, in jwt/api_jws.py) → 21:view(jwt/api_jws.py, start_line=365) → 22:view(jwt/api_jws.py, start_line=350) → 23:view(jwt/api_jws.py, start_line=350) → 24:view(jwt/api_jws.py, start_line=335) → 25:<parse_error>


### C0 fail → C3 success (8 pairs)

**test-locate-06, seed 0**

- first different observation at step 4; first different tool call at step 5 (C0) / 5 (variant): C0 `submit(paginate/__init__.py:189)` vs variant `submit(paginate/__init__.py:283)`
- C0 (submitted, 5 steps, answer `paginate/__init__.py:189`): 1:list_dir(.) → 2:list_dir(paginate) → 3:search(class Page, in paginate) → 4:view(paginate/__init__.py, start_line=131) → 5:submit(paginate/__init__.py:189)
- C3 (submitted, 5 steps, answer `paginate/__init__.py:283`): 1:list_dir(.) → 2:list_dir(paginate) → 3:search(class Page, in paginate) → 4:view(paginate/__init__.py, start_line=131) → 5:submit(paginate/__init__.py:283)

**test-locate-04, seed 2**

- first different observation at step 4; first different tool call at step 5 (C0) / 5 (variant): C0 `view(jwt/algorithms.py, start_line=435)` vs variant `view(jwt/algorithms.py, start_line=280)`
- C0 (context_overflow, 9 steps, answer ``): 1:search(HMAC.*PEM.*SSH.*DER|PEM.*SSH.*DER.*HMAC|) → 2:search(raise.*PEM|raise.*SSH|raise.*DER) → 3:search(HMAC.*secret|secret.*HMAC) → 4:view(jwt/algorithms.py, start_line=290) → 5:view(jwt/algorithms.py, start_line=435) → 6:view(jwt/algorithms.py, start_line=280) → 7:view(jwt/algorithms.py, start_line=295) → 8:view(jwt/algorithms.py, start_line=296) → 9:view(jwt/algorithms.py, start_line=293)
- C3 (submitted, 6 steps, answer `jwt/algorithms.py:296`): 1:search(HMAC.*PEM.*SSH.*DER|PEM.*SSH.*DER.*HMAC|) → 2:search(raise.*PEM|raise.*SSH|raise.*DER) → 3:search(HMAC.*secret|secret.*HMAC) → 4:view(jwt/algorithms.py, start_line=290) → 5:view(jwt/algorithms.py, start_line=280) → 6:submit(jwt/algorithms.py:296)


### C0 success → C3 fail (3 pairs)

**test-fix-05, seed 2**

- first different observation at step 4; first different tool call at step 7 (C0) / 7 (variant): C0 `edit(jwt/api_jws.py)` vs variant `view(jwt/api_jwt.py)`
- C0 (submitted, 12 steps, answer `done`): 1:list_dir(.) → 2:list_dir(jwt) → 3:run_tests() → 4:view(tests/test_regression.py) → 5:view(jwt/api_jws.py) → 6:view(jwt/algorithms.py) → 7:edit(jwt/api_jws.py) → 8:run_tests() → 9:run_tests() → 10:list_dir(tests) → 11:view(tests/test_regression.py) → 12:submit(done)
- C3 (context_overflow, 14 steps, answer ``): 1:list_dir(.) → 2:list_dir(jwt) → 3:run_tests() → 4:view(tests/test_regression.py) → 5:view(jwt/api_jws.py) → 6:view(jwt/algorithms.py) → 7:view(jwt/api_jwt.py) → 8:edit(jwt/api_jws.py) → 9:view(jwt/api_jws.py, start_line=329) → 10:view(jwt/api_jws.py, start_line=170) → 11:view(jwt/__init__.py) → 12:<parse_error> → 13:edit(jwt/api_jws.py) → 14:view(jwt/api_jws.py, start_line=250)

**test-fix-04, seed 0**

- first different observation at step 4; first different tool call at step 8 (C0) / 8 (variant): C0 `edit(jwt/api_jwt.py)` vs variant `edit(jwt/api_jwt.py)`
- C0 (submitted, 10 steps, answer `done`): 1:list_dir(.) → 2:list_dir(jwt) → 3:search(ImmatureSignatureError) → 4:view(jwt/api_jwt.py) → 5:list_dir(tests) → 6:view(tests/test_regression.py) → 7:run_tests() → 8:edit(jwt/api_jwt.py) → 9:run_tests() → 10:submit(done)
- C3 (submitted, 10 steps, answer `done`): 1:list_dir(.) → 2:list_dir(jwt) → 3:search(ImmatureSignatureError) → 4:view(jwt/api_jwt.py) → 5:list_dir(tests) → 6:view(tests/test_regression.py) → 7:run_tests() → 8:edit(jwt/api_jwt.py) → 9:run_tests() → 10:submit(done)


### C0 fail → C4 success (0 pairs)

_none_


### C0 success → C4 fail (0 pairs)

_none_


### C0 fail → C5 success (1 pairs)

**test-locate-06, seed 0**

- first different observation at step 3; first different tool call at step 5 (C0) / 5 (variant): C0 `submit(paginate/__init__.py:189)` vs variant `view(paginate/__init__.py, start_line=195)`
- C0 (submitted, 5 steps, answer `paginate/__init__.py:189`): 1:list_dir(.) → 2:list_dir(paginate) → 3:search(class Page, in paginate) → 4:view(paginate/__init__.py, start_line=131) → 5:submit(paginate/__init__.py:189)
- C5 (submitted, 8 steps, answer `paginate/__init__.py:283`): 1:list_dir(.) → 2:list_dir(paginate) → 3:search(class Page, in paginate) → 4:view(paginate/__init__.py, start_line=131) → 5:view(paginate/__init__.py, start_line=195) → 6:view(paginate/__init__.py, start_line=195) → 7:search(self\.page = self\.last_page, in paginate/__init__.py) → 8:submit(paginate/__init__.py:283)


### C0 success → C5 fail (2 pairs)

**test-locate-03, seed 0**

- first different observation at step 3; first different tool call at step 4 (C0) / 4 (variant): C0 `view(jwt/api_jws.py, start_line=20)` vs variant `search("typ")`
- C0 (submitted, 5 steps, answer `jwt/api_jws.py:28`): 1:list_dir(.) → 2:list_dir(jwt) → 3:search(typ) → 4:view(jwt/api_jws.py, start_line=20) → 5:submit(jwt/api_jws.py:28)
- C5 (submitted, 7 steps, answer `jwt/api_jws.py:26`): 1:list_dir(.) → 2:list_dir(jwt) → 3:search(typ) → 4:search("typ") → 5:view(jwt/api_jws.py) → 6:view(jwt/api_jws.py, start_line=20) → 7:submit(jwt/api_jws.py:26)

**test-fix-04, seed 1**

- first different observation at step 3; first different tool call at step 5 (C0) / 5 (variant): C0 `edit(jwt/api_jwt.py)` vs variant `run_tests()`
- C0 (submitted, 10 steps, answer `done`): 1:list_dir(.) → 2:list_dir(jwt) → 3:search(ImmatureSignatureError) → 4:view(jwt/api_jwt.py) → 5:edit(jwt/api_jwt.py) → 6:run_tests() → 7:search(nbf, in tests) → 8:view(tests/test_regression.py) → 9:run_tests() → 10:submit(done)
- C5 (submitted, 13 steps, answer `done`): 1:list_dir(.) → 2:list_dir(jwt) → 3:search(ImmatureSignatureError) → 4:view(jwt/api_jwt.py) → 5:run_tests() → 6:view(tests/test_regression.py) → 7:edit(jwt/api_jwt.py) → 8:run_tests() → 9:run_tests() → 10:search(nbf, in tests) → 11:search(ImmatureSignatureError, in tests) → 12:view(jwt/api_jwt.py, start_line=280) → 13:submit(done)


### C0 fail → C6 success (8 pairs)

**test-locate-02, seed 2**

- first different observation at step 3; first different tool call at step 4 (C0) / 4 (variant): C0 `submit(itsdangerous/signer.py:132)` vs variant `view(itsdangerous/signer.py, start_line=101)`
- C0 (submitted, 4 steps, answer `itsdangerous/signer.py:132`): 1:list_dir(.) → 2:list_dir(itsdangerous) → 3:view(itsdangerous/signer.py) → 4:submit(itsdangerous/signer.py:132)
- C6 (submitted, 5 steps, answer `itsdangerous/signer.py:127`): 1:list_dir(.) → 2:list_dir(itsdangerous) → 3:view(itsdangerous/signer.py) → 4:view(itsdangerous/signer.py, start_line=101) → 5:submit(itsdangerous/signer.py:127)

**test-locate-06, seed 0**

- first different observation at step 4; first different tool call at step 5 (C0) / 5 (variant): C0 `submit(paginate/__init__.py:189)` vs variant `view(paginate/__init__.py, start_line=231)`
- C0 (submitted, 5 steps, answer `paginate/__init__.py:189`): 1:list_dir(.) → 2:list_dir(paginate) → 3:search(class Page, in paginate) → 4:view(paginate/__init__.py, start_line=131) → 5:submit(paginate/__init__.py:189)
- C6 (submitted, 6 steps, answer `paginate/__init__.py:282`): 1:list_dir(.) → 2:list_dir(paginate) → 3:search(class Page, in paginate) → 4:view(paginate/__init__.py, start_line=131) → 5:view(paginate/__init__.py, start_line=231) → 6:submit(paginate/__init__.py:282)


### C0 success → C6 fail (5 pairs)

**test-fix-04, seed 2**

- first different observation at step 3; first different tool call at step 4 (C0) / 4 (variant): C0 `edit(jwt/api_jwt.py)` vs variant `view(jwt/api_jwt.py, start_line=101)`
- C0 (submitted, 9 steps, answer `done`): 1:list_dir(.) → 2:list_dir(jwt) → 3:view(jwt/api_jwt.py) → 4:edit(jwt/api_jwt.py) → 5:view(jwt/api_jwt.py, start_line=190) → 6:edit(jwt/api_jwt.py) → 7:run_tests() → 8:run_tests() → 9:submit(done)
- C6 (step_limit, 25 steps, answer ``): 1:list_dir(.) → 2:list_dir(jwt) → 3:view(jwt/api_jwt.py) → 4:view(jwt/api_jwt.py, start_line=101) → 5:view(jwt/api_jwt.py, start_line=201) → 6:view() → 7:view(jwt/api_jwt.py, start_line=292) → 8:list_dir(tests) → 9:view(tests/test_regression.py) → 10:run_tests() → 11:edit(jwt/api_jwt.py) → 12:run_tests() → 13:<parse_error> → 14:view(jwt/api_jwt.py, start_line=289) → 15:run_tests() → 16:<parse_error> → 17:view(tests/test_regression.py) → 18:<parse_error> → 19:run_tests() → 20:<parse_error> → 21:run_tests() → 22:<parse_error> → 23:run_tests() → 24:<parse_error> → 25:run_tests()

**test-fix-04, seed 1**

- first different observation at step 4; first different tool call at step 5 (C0) / 5 (variant): C0 `edit(jwt/api_jwt.py)` vs variant `view(jwt/api_jwt.py, start_line=200)`
- C0 (submitted, 10 steps, answer `done`): 1:list_dir(.) → 2:list_dir(jwt) → 3:search(ImmatureSignatureError) → 4:view(jwt/api_jwt.py) → 5:edit(jwt/api_jwt.py) → 6:run_tests() → 7:search(nbf, in tests) → 8:view(tests/test_regression.py) → 9:run_tests() → 10:submit(done)
- C6 (submitted, 10 steps, answer `done`): 1:list_dir(.) → 2:list_dir(jwt) → 3:search(ImmatureSignatureError) → 4:view(jwt/api_jwt.py) → 5:view(jwt/api_jwt.py, start_line=200) → 6:view(jwt/api_jwt.py, start_line=292) → 7:edit(jwt/api_jwt.py) → 8:run_tests() → 9:run_tests() → 10:submit(done)
