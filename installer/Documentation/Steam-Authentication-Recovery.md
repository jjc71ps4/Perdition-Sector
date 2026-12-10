# Steam authentication recovery in 0.2.6-beta.1

The user report confirms successful QR authentication, login, licenses and app
information, followed by a failed authentication poll with FileNotFound that
cancels the download. The pattern is consistent with an outstanding/repeated QR
poll failing after authentication completed; the original live process was not
instrumented, so the precise concurrent callback sequence is inferred.

The official pinned DepotDownloader 3.4.0 binary is unchanged. All 14 pinned
depot/manifest pairs still use one batch with -validate. A small process runner
forwards the downloader's QR/progress/error output using the inherited Windows
console encoding, preserving the original QR block characters. It observes
successful account/login messages and authentication errors without reading or
logging refresh tokens. Native .NET 9 output was checked under code page 437.

After a post-login QR poll failure, setup retries the same batch using the
actual successful account name and the downloader's saved-token option. This
avoids another QR polling session when that token remains valid. A local hint
stores only account name, Windows-user context and timestamp. It is only a
candidate for a token attempt; the official downloader validates real tokens
in its own isolated account store. A hint never proves token availability.

During QR-selected runs every child has standard input closed. If a token is
missing and the official tool tries to prompt for a password, the prompt is
suppressed and that child is stopped. Missing/rejected/expired authentication
receives fresh QR instead. At most two QR attempts and two token attempts are
allowed. Other depot/network failures stop without unnecessary QR requests.
Explicit password mode remains available only when QR is unchecked.

Downloads, caches and the official credential store are retained. The installer
removes only its own account-name hint when it cannot reuse authentication.
No game package or depot recipe is republished by this candidate. A live Steam
installation is still pending user testing; executable fixtures verify the
reported sequence and recovery logic, not actual Steam server behavior.

Primary source inspected at tag DepotDownloader_3.4.0:
- https://github.com/SteamRE/DepotDownloader/blob/DepotDownloader_3.4.0/DepotDownloader/Program.cs
- https://github.com/SteamRE/DepotDownloader/blob/DepotDownloader_3.4.0/DepotDownloader/Steam3Session.cs
- https://github.com/SteamRE/DepotDownloader/blob/DepotDownloader_3.4.0/DepotDownloader/AccountSettingsStore.cs

Source review also confirms that account.config lives in .NET isolated storage,
not simply the working directory. Setup never copies or resets that store.
