# Steam login repair in 0.2.4-beta.1

The previous installer started a new DepotDownloader process for each of 14
pinned depots. After the first success it disabled QR and used a typed login
name plus a local account hint. That hint did not prove a valid refresh token
existed for that account, so the next process could request a password even
though QR was selected.

This candidate sends all 14 depot IDs after one -depot flag and the matching
14 manifest IDs after one -manifest flag. Official DepotDownloader 3.4.0
initializes Steam once for this list and downloads in its given order. The
original depot/manifest IDs and -validate flag are preserved. Final required
game/DLC and 1.10.163 runtime checks must pass before the batch is completed.

QR mode always sends -qr and never -username. It ignores legacy installer
account hints. A failed run retains the PS package, Steam download chunks and
downloader-owned account data. Rerunning setup with QR selected starts a new
QR authentication. Steam still controls session expiry and service access;
this is not a guarantee that Steam will never require another scan. A live
fresh-PC Steam download has not been performed by this candidate's tests.

The obsolete package ZIP textbox, browse button and online/offline checkbox
are removed. The UI always uses the existing verified GitHub download flow.
Internal PackagePath parameters remain for offline regression fixtures.

Upstream source inspected at tag DepotDownloader_3.4.0:
- Program.cs: https://github.com/SteamRE/DepotDownloader/blob/DepotDownloader_3.4.0/DepotDownloader/Program.cs
- Steam3Session.cs: https://github.com/SteamRE/DepotDownloader/blob/DepotDownloader_3.4.0/DepotDownloader/Steam3Session.cs
- ContentDownloader.cs: https://github.com/SteamRE/DepotDownloader/blob/DepotDownloader_3.4.0/DepotDownloader/ContentDownloader.cs

Regression tests use an executable fixture with the upstream list argument
contract. They exercise single-process batching, exact pairing/precision,
stale hints/missing tokens, QR resume, failure/data retention, validation,
and explicit optional password mode. They do not contact Steam.
