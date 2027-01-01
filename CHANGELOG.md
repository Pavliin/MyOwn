# Changelog

All notable changes to this project will be documented in this file. See [commit-and-tag-version](https://github.com/absolute-version/commit-and-tag-version) for commit guidelines.

## [0.1.53](https://github.com/Pavliin/MyOwn/compare/v0.1.52...v0.1.53) (2027-01-01)

### Correctifs

* **deps:** update mailu to 2024.06.85 ([7f8e996](https://github.com/Pavliin/MyOwn/commit/7f8e996a48b884fb55acc8d561aa1a8a82222005))

### Documentation

* **mailu:** record the 2024.06.85 upgrade test ([0972d3b](https://github.com/Pavliin/MyOwn/commit/0972d3bff7e311fb98d2e8a958df877cf26c3c34))
* **nextcloud:** describe how to set up a demo account ([9d15a9e](https://github.com/Pavliin/MyOwn/commit/9d15a9e6c30d84697e9a57c88eddc4b91dacd9fc))
## [0.1.52](https://github.com/Pavliin/MyOwn/compare/v0.1.51...v0.1.52) (2026-12-27)

### Correctifs

* **tuwunel:** refuse invalid SSO usernames instead of generating an ID ([3805f6c](https://github.com/Pavliin/MyOwn/commit/3805f6c821ed60d244257438ef1d07e97b91117b))

### Documentation

* **tuwunel:** record the validated ID fix and how to list other cases ([079cb06](https://github.com/Pavliin/MyOwn/commit/079cb0602757fc24d5547ab6bbe89f63e2629f6a))
## [0.1.51](https://github.com/Pavliin/MyOwn/compare/v0.1.50...v0.1.51) (2026-12-24)

### Correctifs

* **admin:** never create a second admin when rerunning the installer ([2fc3ad9](https://github.com/Pavliin/MyOwn/commit/2fc3ad900dfaacbdacce6e1bd8c9c5efac368bdb))
* **jellyfin:** let LAN devices reach port 8096 again ([cc82bb1](https://github.com/Pavliin/MyOwn/commit/cc82bb1e0e4beca4655f10a89ae74a5f1179a1d7))

### Documentation

* record the Jellyfin LAN port regression ([c6e3150](https://github.com/Pavliin/MyOwn/commit/c6e3150902e43f9f551afcbd3f4b8b93e91f7950))
## [0.1.50](https://github.com/Pavliin/MyOwn/compare/v0.1.49...v0.1.50) (2026-12-17)

### Fonctionnalités

* **nextcloud:** each account only sees the members of its groups ([a2e8c59](https://github.com/Pavliin/MyOwn/commit/a2e8c592f14ffbbb4eb0aff1f971d26f839e0133))
## [0.1.49](https://github.com/Pavliin/MyOwn/compare/v0.1.48...v0.1.49) (2026-12-17)

### Fonctionnalités

* **authentik:** require MFA at login for administrators ([15f76ed](https://github.com/Pavliin/MyOwn/commit/15f76ed4f70da42453673b457ac364bf47204e14))
* **gitops:** isolate each application namespace with NetworkPolicies ([9c96412](https://github.com/Pavliin/MyOwn/commit/9c964129090c6f96cff00483fca988462228f400))
* **install:** encrypt Secrets at rest in the k3s datastore ([386b0d6](https://github.com/Pavliin/MyOwn/commit/386b0d67cb7f54f03581a8dc9bb7b5d59ec26d7a))
* **wireguard:** add a preshared key to every new tunnel peer ([d2ddb14](https://github.com/Pavliin/MyOwn/commit/d2ddb148e1f64778a643e174413b5f6265ab4f7c))

### Correctifs

* **gitops:** harden the security context of backup jobs and own workloads ([7a8ca96](https://github.com/Pavliin/MyOwn/commit/7a8ca96a1727554489af4d43bae840ff88224d36))
* **traefik:** redirect HTTP to HTTPS and send HSTS ([6cf3b05](https://github.com/Pavliin/MyOwn/commit/6cf3b055406f2e1f055e74132fb1fb996c93fedb))
* **vaultwarden:** keep the /admin panel off the internet ([2f47ef1](https://github.com/Pavliin/MyOwn/commit/2f47ef114088f83e298921c6cfb720c3b6eae121))

### Documentation

* **notes:** keep the webcal refresh note free of installation details ([29dab84](https://github.com/Pavliin/MyOwn/commit/29dab844f906af090cbead29544996c5e1f0cdbf))
* record admin MFA, Vaultwarden admin filter and HSTS ([a8c1421](https://github.com/Pavliin/MyOwn/commit/a8c1421b396a488cacaa2de53a722e3377677fc0))
* record namespace isolation and pod hardening ([430a4e6](https://github.com/Pavliin/MyOwn/commit/430a4e65f7f184114c8baf9e545ea97fb12fb500))
* record Secrets encryption, WireGuard preshared keys and disk encryption ([092da5d](https://github.com/Pavliin/MyOwn/commit/092da5d18b11e049bd33dc02fb2211b3818a2853))
* record the CI hardening ([778411d](https://github.com/Pavliin/MyOwn/commit/778411d1b7a3ad13a61a99a8d3fdbc87b39ab29d))
## [0.1.48](https://github.com/Pavliin/MyOwn/compare/v0.1.47...v0.1.48) (2026-12-17)

### Correctifs

* **nextcloud:** refresh calendar subscriptions hourly, drop the announcements app ([8fe15b8](https://github.com/Pavliin/MyOwn/commit/8fe15b8752cdacd770934dc715b11a1351b40a3c))
## [0.1.47](https://github.com/Pavliin/MyOwn/compare/v0.1.46...v0.1.47) (2026-12-16)

### Correctifs

* **nextcloud:** run background jobs with a system cron ([709f4e5](https://github.com/Pavliin/MyOwn/commit/709f4e58ee50a01d13310d37c33c75bd335acbca))
## [0.1.46](https://github.com/Pavliin/MyOwn/compare/v0.1.45...v0.1.46) (2026-12-09)

### Fonctionnalités

* **authentik:** restrict every application to myown-famille and myown-admins ([d96ec3d](https://github.com/Pavliin/MyOwn/commit/d96ec3dcd16bb0a2288a853d65cfa4be1bc58c56))

### Correctifs

* **authentik:** never skip TOTP in self-service account recovery ([aeaacac](https://github.com/Pavliin/MyOwn/commit/aeaacaca1271e940f4957cf6a05565aa471ce5b8))

### Documentation

* **manuel:** authenticator required for recovery, Aegis tutorial with screenshots ([b80e284](https://github.com/Pavliin/MyOwn/commit/b80e284b13fb6bd19aa47bdab8bb80c77e041c67))
## [0.1.45](https://github.com/Pavliin/MyOwn/compare/v0.1.44...v0.1.45) (2026-12-03)

### Fonctionnalités

* **authentik:** visible passkey login button under the username field ([d5465b9](https://github.com/Pavliin/MyOwn/commit/d5465b9713329b48e60ff0dc8c77164302357752))

### Documentation

* **passkeys:** production validation, Bitwarden provider and blueprint apply ([f5a7390](https://github.com/Pavliin/MyOwn/commit/f5a7390a1ef44860c6d9664d06593061c243c294))
## [0.1.44](https://github.com/Pavliin/MyOwn/compare/v0.1.43...v0.1.44) (2026-12-03)

### Fonctionnalités

* **authentik:** optional passwordless login with passkeys ([489b445](https://github.com/Pavliin/MyOwn/commit/489b44511d27416bb5221f086394d795badc4e57))

### Correctifs

* **authentik:** keep login MFA disabled when default blueprints re-apply ([f30e55c](https://github.com/Pavliin/MyOwn/commit/f30e55c382e2d4c32811cbc0a92579ee0e1c0dff))
## [0.1.43](https://github.com/Pavliin/MyOwn/compare/v0.1.42...v0.1.43) (2026-12-03)

### Documentation

* **noeud-ami:** real Raspberry Pi node, its pitfalls and the outside test ([7721894](https://github.com/Pavliin/MyOwn/commit/77218949612a8da2d7324fcd11446513e65162a9))
* **noeud-ami:** step-by-step friend node guide on the help site ([6319705](https://github.com/Pavliin/MyOwn/commit/6319705adf4e906f354052200af54d498eab0765))
## [0.1.42](https://github.com/Pavliin/MyOwn/compare/v0.1.41...v0.1.42) (2026-11-30)

### Correctifs

* **certs:** wait for the consumer to serve the new certificate before judging ([36503e6](https://github.com/Pavliin/MyOwn/commit/36503e66eb65f268e430c5442f03a51782bec9b1))

### Documentation

* **alerts:** record the real announcement in the admin room ([9b8d7cf](https://github.com/Pavliin/MyOwn/commit/9b8d7cf6ed8bafa9075f04e8f3cda9f792223a7b))
## [0.1.41](https://github.com/Pavliin/MyOwn/compare/v0.1.40...v0.1.41) (2026-11-29)

### Fonctionnalités

* **alerts:** announce failed Jobs in the administrators' Matrix room ([af34892](https://github.com/Pavliin/MyOwn/commit/af3489242d821825c9490337c3a70489deaa7108))
* **certs:** certs-status script, Kuma expiry warning and a CI job for the sync ([47481d8](https://github.com/Pavliin/MyOwn/commit/47481d817c6406dcc90578a384b9dc593d900e8c))

### Correctifs

* **certs:** never publish an expired certificate to Mailu or LiveKit ([68cee19](https://github.com/Pavliin/MyOwn/commit/68cee199514fbfcdb68c10088f36d738d23a69fb))
* **mailu:** only let front reach Dovecot ([6ba1168](https://github.com/Pavliin/MyOwn/commit/6ba1168cb24df9042631d02440a4edb619075e3b))
* **mailu:** only let Mailu pods reach the admin ([51f0241](https://github.com/Pavliin/MyOwn/commit/51f02413a6c4981bdc44198af4040b3b3458a2ce))

### Documentation

* **alerts:** the failed-Job alert, how to try it, and its limits ([6e94ba4](https://github.com/Pavliin/MyOwn/commit/6e94ba47d8138ff185422e96edb3ba9d2a4fa048))
* **certs:** how to check certificates, what the sync refuses, and the dev token ([7281a08](https://github.com/Pavliin/MyOwn/commit/7281a087af57b3e424fd064fc80ce781cd74599d))
* **ia:** say how to clean up an installation that deployed Ollama ([8877c32](https://github.com/Pavliin/MyOwn/commit/8877c32f7de0f48c3fb5975ef6b2e6bf849a83c1))
* **ia:** take local AI out of the roadmap, make it a background topic ([1d73407](https://github.com/Pavliin/MyOwn/commit/1d73407650db4de0d6f4858064e29e39730f0f3e))
* **mailu:** record the admin exposure and the second NetworkPolicy ([4a2e784](https://github.com/Pavliin/MyOwn/commit/4a2e784b6f1b79b00d260b4cdf298225532f4ef1))
* **mailu:** record the passwordless Dovecot finding and its NetworkPolicy ([599e1fc](https://github.com/Pavliin/MyOwn/commit/599e1fc88b15f9f9d5e704d9fb3127eb1dc18377))
## [0.1.40](https://github.com/Pavliin/MyOwn/compare/v0.1.39...v0.1.40) (2026-11-29)

### Fonctionnalités

* **noeud-ami:** off-site copy of Restic repositories to a friend node ([cbfef09](https://github.com/Pavliin/MyOwn/commit/cbfef09b9cde0bad43ffa164f7252b40c06fde3b))

### Correctifs

* **admin:** wait for the recovery flow blueprint on a fresh install ([8df6b2a](https://github.com/Pavliin/MyOwn/commit/8df6b2a1b8a3417279f15a4edbd812d81cb7b57f))
* **install:** wait for k3s to create CoreDNS before restarting it ([953468a](https://github.com/Pavliin/MyOwn/commit/953468ae196c6290311c61196dad4ecc47ce2f26))

### Documentation

* **noeud-ami:** document the friend node and its VM validation ([485f6c3](https://github.com/Pavliin/MyOwn/commit/485f6c37ef0bc336f26861e5294c3a5f0b4e3f67))
## [0.1.39](https://github.com/Pavliin/MyOwn/compare/v0.1.38...v0.1.39) (2026-11-28)

### Fonctionnalités

* **aide:** serve the help site from each installation ([5524f04](https://github.com/Pavliin/MyOwn/commit/5524f04cab6a540e7840e435160eec02650433cf))

### Documentation

* **aide:** document the help site served by each installation ([56e0eda](https://github.com/Pavliin/MyOwn/commit/56e0edab2cb21a52050b505f9f80805e1b3b6388))
* no value of one installation left in the docs ([1d38fb8](https://github.com/Pavliin/MyOwn/commit/1d38fb80ab7253146e90d9e3fcb4d03cfc114ce6))
## [0.1.38](https://github.com/Pavliin/MyOwn/compare/v0.1.37...v0.1.38) (2026-11-28)

### Fonctionnalités

* **backup:** off-machine copy of the secrets backup on a USB key ([d6bc771](https://github.com/Pavliin/MyOwn/commit/d6bc771e99f63e6fd7242c666f081a7dda724bde))
* **backup:** restore the secrets from the USB key on a new server ([2dfee4e](https://github.com/Pavliin/MyOwn/commit/2dfee4e6124f510180f02c3230239a4b4149162a))
* **secrets:** no secret files in the repo, not even encrypted ([4b4d308](https://github.com/Pavliin/MyOwn/commit/4b4d3083458d4916c78bd5bbaacb0458e97814f3))

### Correctifs

* **authentik:** apply default blueprints before ours on fresh installs ([f9cccc1](https://github.com/Pavliin/MyOwn/commit/f9cccc16f81f3b6cacc22c3d2b368f83064c3b0d))
* **dns:** replace Quad9 with Google next to Cloudflare ([d2d5c42](https://github.com/Pavliin/MyOwn/commit/d2d5c4289276fca92c5b603b74d0f3454cc20d84))
* **install:** work around AppArmor blocking signals in containers ([c32e1e2](https://github.com/Pavliin/MyOwn/commit/c32e1e231f3eb05df9418e0f9497d9522c40df31))
* **jellyfin:** retry the SSO plugin install ([14534f4](https://github.com/Pavliin/MyOwn/commit/14534f48510a80acf28c1071de91539f271e16e4))
* **nextcloud:** add a startup probe covering major-upgrade migrations ([ead1417](https://github.com/Pavliin/MyOwn/commit/ead14173863ef1487f464b30238f50babc64da94))

### Documentation

* **authentik:** document OIDC client secret rotation ([aeab4cb](https://github.com/Pavliin/MyOwn/commit/aeab4cb7a300c444862eedef29f2783fcb0ab694))
* bring CLAUDE.md current state up to date (step 5 design validated) ([8353b9c](https://github.com/Pavliin/MyOwn/commit/8353b9c71d654c04cf97fae86218b49067b0bfaa))
* disk-loss recovery procedure, validated in a fresh VM ([f6b8c51](https://github.com/Pavliin/MyOwn/commit/f6b8c51fac941467aca756f20a21784b509f6e43))
* **jellyfin:** record the 12.4 production validation ([4c0e55d](https://github.com/Pavliin/MyOwn/commit/4c0e55dbf3b2c645c503628e542e8bcced1196d3))
* **nextcloud:** document the 35 upgrade incident in production ([bb61305](https://github.com/Pavliin/MyOwn/commit/bb61305281bc7ef6e005f2ed260baf19b4b4f02b))
* record the Immich admin untangling on prod ([ce34056](https://github.com/Pavliin/MyOwn/commit/ce340566a91c7f972c30e126612ab6e089b8e61d))
* record the USB copy of the secrets backup on prod ([d1e7df5](https://github.com/Pavliin/MyOwn/commit/d1e7df54fe09eeba0af0bc1cefdc8745c1de4534))
* step 5 implemented, released and migrated on prod ([87760af](https://github.com/Pavliin/MyOwn/commit/87760af19f5da6aedd179efc458a63d7b94bd8d1))
## [0.1.37](https://github.com/Pavliin/MyOwn/compare/v0.1.36...v0.1.37) (2026-11-28)

### Fonctionnalités

* **immich:** upgrade to Immich v3.4.2 ([0825aa4](https://github.com/Pavliin/MyOwn/commit/0825aa4afed97c7faec42b416b79bf9918700d4a))
* **jellyfin:** upgrade to Jellyfin 12.4 (chart 3.7.0) ([f50461a](https://github.com/Pavliin/MyOwn/commit/f50461a2a4b086d518678c30803d81ade9594d94))
* **nextcloud:** upgrade to Nextcloud 35 (chart 9.4.5) ([86476f4](https://github.com/Pavliin/MyOwn/commit/86476f48946c33759b27a86e21bb7e59d7708ec1))

### Correctifs

* **uptime-kuma:** bump to 2.5.12 for security fixes ([1f63630](https://github.com/Pavliin/MyOwn/commit/1f6363059ad5b90f2d98715e00c13a7c4f953d5e))

### Documentation

* **immich:** document the v3 upgrade ([6c59ac6](https://github.com/Pavliin/MyOwn/commit/6c59ac68ec14c34e533ee36f8782a016d51ed332))
* **jellyfin:** document the 12 upgrade procedure ([048abda](https://github.com/Pavliin/MyOwn/commit/048abda822ec46197f0725b90806b68edcbf8001))
* **mailu:** record the Sieve filter fix as validated in real use ([4e3a255](https://github.com/Pavliin/MyOwn/commit/4e3a25592f1f63a85ba48a3fc8d77b9dde3736fa))
* **nextcloud:** document the 35 upgrade and post-upgrade steps ([776afd4](https://github.com/Pavliin/MyOwn/commit/776afd4d76351bf386f57b9b5424cc62820af13e))
## [0.1.36](https://github.com/Pavliin/MyOwn/compare/v0.1.35...v0.1.36) (2026-11-24)

### Correctifs

* **mailu:** add the webmail ManageSieve listener on front ([1ef6c82](https://github.com/Pavliin/MyOwn/commit/1ef6c82bdbc11c8638ca3ea86a88dea2c61570b9))
* **traefik:** pin image 3.7.20 ahead of k3s for security fixes ([47a84d2](https://github.com/Pavliin/MyOwn/commit/47a84d2011ec148b87a9682bf806afa9539fe3d6))
## [0.1.35](https://github.com/Pavliin/MyOwn/compare/v0.1.34...v0.1.35) (2026-11-23)

### Fonctionnalités

* **authentik:** myown-admins group, source of truth for admin rights ([34e85a4](https://github.com/Pavliin/MyOwn/commit/34e85a4fbb47f8e780faf4acfc0951f58ad1f448))
* **install:** myown-admin tool for the admin account, vault and handover ([c56cbe6](https://github.com/Pavliin/MyOwn/commit/c56cbe684d5b86f608d46ca9256737a3a0a9a3db))
* **secrets:** generated Tuwunel bot credentials, technical Immich admin ([70af82f](https://github.com/Pavliin/MyOwn/commit/70af82fd34215b4ed04dc7e00a8434d219490d41))

### Correctifs

* **jellyfin:** admin rights follow myown-admins, setup runnable from the installer ([675c51f](https://github.com/Pavliin/MyOwn/commit/675c51f15ad9844aa5ef069e770123cef076467b))

### Documentation

* admin accounts, vault and handover with myown-admin ([1f04246](https://github.com/Pavliin/MyOwn/commit/1f042466578bff9d7440e1a4be62fbfe22ed929c))
* **mailu:** record the server-side apply leftover hit in production ([2e2fcc7](https://github.com/Pavliin/MyOwn/commit/2e2fcc7759e2b8192772a2d6cc8175d79252a2ca))
## [0.1.34](https://github.com/Pavliin/MyOwn/compare/v0.1.33...v0.1.34) (2026-11-23)

### Correctifs

* **deps:** bump Authentik image to 2026.5.8 ([04e543a](https://github.com/Pavliin/MyOwn/commit/04e543a5a781b33bbb6ab873b7241806a55ff2c1))
* **mailu:** bump images to 2024.06.72 for Roundcube security fixes ([d99aa1a](https://github.com/Pavliin/MyOwn/commit/d99aa1ae9a9e072012c218c5923a53b0f45637aa))

### Documentation

* **mailu:** document the 2024.06.72 upgrade and dropped override ([ce23548](https://github.com/Pavliin/MyOwn/commit/ce2354882fc754848fa7ae5b9a39d41f3607217f))
## [0.1.33](https://github.com/Pavliin/MyOwn/compare/v0.1.32...v0.1.33) (2026-11-22)

### Correctifs

* **jellyfin:** create the wizard user before setting it ([1223865](https://github.com/Pavliin/MyOwn/commit/12238652b4f69d5442bb07a4c6abb45e379309d3))
* **vaultwarden:** pin image 1.37.5 for current Bitwarden clients ([466e752](https://github.com/Pavliin/MyOwn/commit/466e75221a835a11d4bbe5339afd0da5a0deb3b6))

### Documentation

* bring CLAUDE.md current state up to date (independent install step 4) ([e785630](https://github.com/Pavliin/MyOwn/commit/e7856309d257290935148cdfcff7d58a43b7f3cb))
* **install:** record step 5 VM validation results ([45300a1](https://github.com/Pavliin/MyOwn/commit/45300a1e39f30f87d28e3bfd4c559e87423ad8f9))
* **install:** step 5 admin model — myown-admins group, Vaultwarden organization, handover ([82a72bb](https://github.com/Pavliin/MyOwn/commit/82a72bb8c0fc4ed0bbe987c651a826f5cac1632d))
## [0.1.32](https://github.com/Pavliin/MyOwn/compare/v0.1.31...v0.1.32) (2026-10-29)

### Fonctionnalités

* **install:** network levels B (lan) and C (internet), no domainless level ([8b70db0](https://github.com/Pavliin/MyOwn/commit/8b70db0c01c1b9fe084c0dbd7c56c87f241c1df9))

### Correctifs

* **authentik:** every SSO blueprint declares the shared email scope mapping ([71e1f3b](https://github.com/Pavliin/MyOwn/commit/71e1f3b444c506dd3b81e401cb235a19914c1ea9))
* **gitops:** declare the wildcard certificate on every public Ingress ([4cea06a](https://github.com/Pavliin/MyOwn/commit/4cea06ab9b4ba4aa9a7e9e208f072f3902745be1))
* **install:** accurate LiveKit/Mailu labels, print box settings once ([c8d13da](https://github.com/Pavliin/MyOwn/commit/c8d13da27651cf8a02840d89904b094c6cc23699))
* **install:** don't abort when the admin VPN interface is absent ([c6eba7e](https://github.com/Pavliin/MyOwn/commit/c6eba7e651111dd97145b14d83882a0b490ad086))

### Documentation

* network levels B/C, domain required, dedyn.io trial option ([84cabf0](https://github.com/Pavliin/MyOwn/commit/84cabf08361fe4a20871891da8abddc7058cfbe7))
## [0.1.31](https://github.com/Pavliin/MyOwn/compare/v0.1.30...v0.1.31) (2026-10-27)

### Correctifs

* **secrets:** correct the cluster-secrets.py path in the installer and CI ([ce4ea8d](https://github.com/Pavliin/MyOwn/commit/ce4ea8d4ced41efab443993fb8aa98ec5a302bf3))

### Documentation

* bring CLAUDE.md current state up to date (independent install steps 1-3) ([566a106](https://github.com/Pavliin/MyOwn/commit/566a106c14184292e4c337c0218358c5817537c0))
## [0.1.30](https://github.com/Pavliin/MyOwn/compare/v0.1.29...v0.1.30) (2026-10-27)

### Fonctionnalités

* **secrets:** daily encrypted backup of the generated Secrets ([61795c8](https://github.com/Pavliin/MyOwn/commit/61795c86132bd825767ee848ca040c7688d49a61))
* **secrets:** restore script for the secrets backup ([2f480e9](https://github.com/Pavliin/MyOwn/commit/2f480e944163672cdd19cdc69a94f5a37520112e))

### Correctifs

* **secrets:** rename secrets.py so it no longer shadows Python's secrets module ([e54ddc4](https://github.com/Pavliin/MyOwn/commit/e54ddc4e455053b726b7d80edc4b548e338fe88d))

### Documentation

* secrets backup, restore procedure and off-machine limit ([66741b4](https://github.com/Pavliin/MyOwn/commit/66741b42a0543be9a80c55db03dfd1195df6a728))
## [0.1.29](https://github.com/Pavliin/MyOwn/compare/v0.1.28...v0.1.29) (2026-10-27)

### Fonctionnalités

* **secrets:** every service secret generated in-cluster, KSOPS sources removed ([d5029e5](https://github.com/Pavliin/MyOwn/commit/d5029e54c5291646131636979e108c9d6b082038))

### Documentation

* record the step 3a production rollout ([d55a557](https://github.com/Pavliin/MyOwn/commit/d55a557e3aa0dec04d38d9559bc2656187470f03))
* secrets generated in-cluster, KSOPS no longer needed to install ([948948d](https://github.com/Pavliin/MyOwn/commit/948948decd32aac88ca60f10c8a707d17fa238c9))
## [0.1.28](https://github.com/Pavliin/MyOwn/compare/v0.1.27...v0.1.28) (2026-10-27)

### Fonctionnalités

* **secrets:** plaintext Authentik blueprints and Tuwunel config, OIDC secrets generated in-cluster ([2d734c4](https://github.com/Pavliin/MyOwn/commit/2d734c404d8a7393c32b126a0381001023a98995))

### Documentation

* plaintext blueprints and Tuwunel config, blueprint instance relink ([c95553c](https://github.com/Pavliin/MyOwn/commit/c95553c41987e06fc54e4cf491f47e9f2292798f))
* record the step 2 production rollout ([ab70598](https://github.com/Pavliin/MyOwn/commit/ab70598af0de8d412cbbb61e34979f7c19d20ae7))
## [0.1.27](https://github.com/Pavliin/MyOwn/compare/v0.1.26...v0.1.27) (2026-10-27)

### Fonctionnalités

* **dns:** provider-agnostic ACME credentials and DynDNS via ddns-updater ([e8b07d4](https://github.com/Pavliin/MyOwn/commit/e8b07d41487bf6d137e2ab402ae14d2c3a19e4ce))

### Correctifs

* **livekit:** drop dev-only TLS overrides from lk-jwt-service, fix full-access homeserver ([743c519](https://github.com/Pavliin/MyOwn/commit/743c5192165d99c29bbb00764c98f20401beee30))
* **livekit:** take the full-access homeserver from the install domain ([45a9eb2](https://github.com/Pavliin/MyOwn/commit/45a9eb2e2fc0c57c1602502c13f7829f8c68124c))
* **uptime-kuma:** drop the leftover mkcert CA mount and stale mkcert comments ([60fbad4](https://github.com/Pavliin/MyOwn/commit/60fbad47ce5f9809c7fc6db8094b3619559bc915))

### Documentation

* generic DNS provider and DynDNS in the install and admin manuals ([623b481](https://github.com/Pavliin/MyOwn/commit/623b481795386d501d959b89fff2406a88608862))
## [0.1.26](https://github.com/Pavliin/MyOwn/compare/v0.1.25...v0.1.26) (2026-10-27)

### Fonctionnalités

* **gitops:** drop the myown-*.local names, one <service>.<domain> scheme ([b5bbcb9](https://github.com/Pavliin/MyOwn/commit/b5bbcb98e9d6ac0f42e82302dd0c3ba44581277a))

### Documentation

* describe the single naming scheme in the install manual and notes ([115db23](https://github.com/Pavliin/MyOwn/commit/115db2364e8e94ce2045b41fb151d6fd4dc186cf))
* record the k3d eviction cascade on a full disk ([88b68a9](https://github.com/Pavliin/MyOwn/commit/88b68a98b3d928666f50e74320e5d3a8e0622586))
## [0.1.25](https://github.com/Pavliin/MyOwn/compare/v0.1.24...v0.1.25) (2026-10-22)

### Fonctionnalités

* **gitops:** admin tools on <tool>.<domain>, LAN/VPN only; public status page only ([7707bde](https://github.com/Pavliin/MyOwn/commit/7707bde0f6e708a237b59924f372b975520283de))

### Correctifs

* **traefik:** keep the real client address (externalTrafficPolicy: Local) ([bc758f3](https://github.com/Pavliin/MyOwn/commit/bc758f3daa10a5da467c62b085284e94107c7a8d))

### Documentation

* add level-A, signature and client-IP points to the install design ([ff5f5b5](https://github.com/Pavliin/MyOwn/commit/ff5f5b589dc1c5aa14d1d74076d3c72792f602e3))
* admin tool URLs, Uptime Kuma exposure finding, VPN limitation ([2875abc](https://github.com/Pavliin/MyOwn/commit/2875abcdfc34c4ca47715f13a12835c6f971db9d))
## [0.1.24](https://github.com/Pavliin/MyOwn/compare/v0.1.23...v0.1.24) (2026-10-22)

### Fonctionnalités

* **gitops:** make the domain and repository install-time values ([388af7b](https://github.com/Pavliin/MyOwn/commit/388af7b6854ac98b6967a7d0f0e7a909c383c533))

### Documentation

* design independent installs (network levels A/B/C, generated secrets) ([50a7b51](https://github.com/Pavliin/MyOwn/commit/50a7b512f892eefed8ef1866598ad245f44e3994))
* document the domain parameter and its one-time migration ([4587746](https://github.com/Pavliin/MyOwn/commit/4587746fd78e7da46212d895a7a7a0a80f8f9a79))
* document the SOPS guard and husky hooks in worktrees ([ff7b2e9](https://github.com/Pavliin/MyOwn/commit/ff7b2e907497c049671e3b4eebc07e7a5153e6e7))
## [0.1.23](https://github.com/Pavliin/MyOwn/compare/v0.1.22...v0.1.23) (2026-10-22)

### Correctifs

* **gandi-dyndns:** replace the leaked Gandi PAT ([a53236a](https://github.com/Pavliin/MyOwn/commit/a53236aebeec81e7399bf3b036dbca8ab0b3f85d))

### Documentation

* **manuel-utilisateur:** fix Vaultwarden SSO login steps ([e4f5c58](https://github.com/Pavliin/MyOwn/commit/e4f5c58b743ca12af62c0266ef125fe3d7e2f4d5))
* record the Gandi PAT leak through a SOPS key name ([9c46022](https://github.com/Pavliin/MyOwn/commit/9c460226856f34a33903bda0b59268b4d5fb9ad2))
* record the root Helm migration on dev and the mini PC ([e6a97a2](https://github.com/Pavliin/MyOwn/commit/e6a97a242385db2d285701d7eca897755c4694cc))
* refresh user and admin manuals against current state ([ffa32f2](https://github.com/Pavliin/MyOwn/commit/ffa32f2361fc1c73a8fa7c421e891157e73bc6d0))
## [0.1.22](https://github.com/Pavliin/MyOwn/compare/v0.1.21...v0.1.22) (2026-10-16)

### Fonctionnalités

* **gitops:** root injects its own revision into child Applications ([1c852d4](https://github.com/Pavliin/MyOwn/commit/1c852d451de51e3cb3d54db0ec818a4d3c50f4cb))

### Documentation

* document root's revision injection and the new release workflow ([e32818a](https://github.com/Pavliin/MyOwn/commit/e32818a3c38c0b4500488082589d43b46ddcdff0))

## [0.1.21](https://github.com/Pavliin/MyOwn/compare/v0.1.20...v0.1.21) (2026-10-15)

### Correctifs

* **gandi-dyndns:** use Gandi's 300s minimum TTL and show API errors ([a30e1d0](https://github.com/Pavliin/MyOwn/commit/a30e1d00f56176a72ea38a4cc7b26c3f2d93aa1f))

### Documentation

* record the Gandi DynDNS root cause (expired PAT + TTL minimum) ([85d2411](https://github.com/Pavliin/MyOwn/commit/85d2411faaddebc3e1148ab79ded455c7bacc5ea))

## [0.1.20](https://github.com/Pavliin/MyOwn/compare/v0.1.19...v0.1.20) (2026-10-15)

### Fonctionnalités

* **install:** bare-metal k3s target with per-service selection ([deb5720](https://github.com/Pavliin/MyOwn/commit/deb572009677fc45885c83efaeba11b85d9ad10c))
* **install:** make every service start on a fresh machine, show router setup ([20bcd04](https://github.com/Pavliin/MyOwn/commit/20bcd04d02295085c4b913baf38e28c653e2f622))

### Correctifs

* **gandi-dyndns:** rotate the expired Gandi PAT ([50cb89a](https://github.com/Pavliin/MyOwn/commit/50cb89a1dc40db3beca6e3fb9fc0a024aefdd0d2))
* **uptime-kuma:** make the dev mkcert-ca volume optional ([d39c000](https://github.com/Pavliin/MyOwn/commit/d39c000221a31374e858a070723400e4972513b7))

### Documentation

* bring CLAUDE.md current state up to date ([9b209c3](https://github.com/Pavliin/MyOwn/commit/9b209c33587d508fd3a42e3dc169223d8e303b32))
* document the k3s installer and service selection ([2eb0c53](https://github.com/Pavliin/MyOwn/commit/2eb0c5384a4c4d12b70c54cbf5b74403fbefaf8d))
* point the social network track to the new Archipel repo ([b2adf9c](https://github.com/Pavliin/MyOwn/commit/b2adf9c2694a4116f862d426d755de634456285d))
* record per-service fresh-install results and the Gandi PAT issue ([5ca3771](https://github.com/Pavliin/MyOwn/commit/5ca37716a4b2054348b4e39f90a14e7b33484be4))

## [0.1.19](https://github.com/Pavliin/MyOwn/compare/v0.1.18...v0.1.19) (2026-10-03)

### Fonctionnalités

* **phase5:** add CalDAV writer for events and tasks ([1f8667b](https://github.com/Pavliin/MyOwn/commit/1f8667bfdc94d2491a4f957c93e249b5e5277fbe))
* **phase5:** add explicit per-service opt-in gate ([93fd85e](https://github.com/Pavliin/MyOwn/commit/93fd85eec5035869110418396d2d1ca221c8fe14))
* **phase5:** add Matrix DM proposal channel with real /sync long-poll ([1300886](https://github.com/Pavliin/MyOwn/commit/1300886c283abb3b20bba1f6c4cc665b27276c7b)), references [#etat-du-systeme](https://github.com/Pavliin/MyOwn/issues/etat-du-systeme)
* **phase5:** add orchestrator tying every connector together ([a87da93](https://github.com/Pavliin/MyOwn/commit/a87da93161538a4e01d8dff1dcf929f8b04a1d66))
* **phase5:** add per-user IA memory file over Nextcloud WebDAV ([b922897](https://github.com/Pavliin/MyOwn/commit/b9228979812b4b25b8e366972dfcfcb608785d83))
* **phase5:** add real IMAP connector to Mailu (read-only) ([3c4c4f6](https://github.com/Pavliin/MyOwn/commit/3c4c4f6158388d706deb2b972c656d6fe7aa4cd5))
* **phase5:** add structured extraction pipeline (Qwen3/Ollama) ([3758fc3](https://github.com/Pavliin/MyOwn/commit/3758fc3db001c2380e92786717ead0aa3cba2e94))
* **phase5:** add user directory resolver (Authentik -> Matrix/Nextcloud/Mailu) ([deacadd](https://github.com/Pavliin/MyOwn/commit/deacaddf7872edf03adef039602ad895424c635b))
* **tuwunel:** auto-join new accounts to the [#etat](https://github.com/Pavliin/MyOwn/issues/etat)-du-systeme room ([f3ee85e](https://github.com/Pavliin/MyOwn/commit/f3ee85e16ea195c9c9b6f6742b7dffef6e6ee9d3)), references [#etat-du-systeme](https://github.com/Pavliin/MyOwn/issues/etat-du-systeme)

### Correctifs

* **jellyfin:** expose native port 8096 on LAN for Android TV clients ([a83479c](https://github.com/Pavliin/MyOwn/commit/a83479c0b95de996c507fe1c25e16dbcf4b9de40))
* **phase5:** correct timezone conversion and vague proposal wording ([93f718f](https://github.com/Pavliin/MyOwn/commit/93f718f5388d54905498e8f507ec3bfd42ad6614))
* **phase5:** default event duration instead of zero-length entries ([c7cadde](https://github.com/Pavliin/MyOwn/commit/c7caddeecd12f3ade99b9d8c1b397023e6949180))
* **phase5:** name the target task list, add mail date to proposals ([0f98ec2](https://github.com/Pavliin/MyOwn/commit/0f98ec2d18371258c2c6e84056f52c8dbedc48e7))
* **phase5:** reject inconsistent/past-dated extractions, longer Ollama timeout ([f4110a9](https://github.com/Pavliin/MyOwn/commit/f4110a990435e1c2e3078a011d82197ae892a5ca))
* **phase5:** support the mini PC as a target, fix malformed matrix_id ([1cc47aa](https://github.com/Pavliin/MyOwn/commit/1cc47aaa889ba54a186478c4d044ea91b620b038))

### Documentation

* **mailu:** document Roundcube IMAP session gotcha, prepare Phase 5 handoff ([a61bc42](https://github.com/Pavliin/MyOwn/commit/a61bc423543e5b4a2728c3f58a613d0bafd943e5))
* **phase5:** document the real mail pipeline implementation and bugs ([5292dcd](https://github.com/Pavliin/MyOwn/commit/5292dcdfb1f29fdeaed14010ac0482617a86a4a4)), references [#167](https://github.com/Pavliin/MyOwn/issues/167)
## [0.1.18](https://github.com/Pavliin/MyOwn/compare/v0.1.17...v0.1.18) (2026-09-17)

### Fonctionnalités

* **pihole:** add DNS ad-blocking as a host-level Docker container ([ed3dfef](https://github.com/Pavliin/MyOwn/commit/ed3dfefda3f1866dddd558dd14bfb0775ab6227d))

### Documentation

* **roadmap:** flesh out Phase 5 kickoff prerequisites and remaining work ([3c2796b](https://github.com/Pavliin/MyOwn/commit/3c2796bb2a94a92a78253980bd25eaf004ef878e))
* **tuwunel:** document username-with-space gotcha breaking Matrix IDs ([eb43b1e](https://github.com/Pavliin/MyOwn/commit/eb43b1ea6301f6894b1e9dda748454aac57c2d30))

## [0.1.17](https://github.com/Pavliin/MyOwn/compare/v0.1.16...v0.1.17) (2026-09-12)

### Correctifs

* **argocd:** make root's sync fully manual, matching real practice ([986b2a3](https://github.com/Pavliin/MyOwn/commit/986b2a3360f03fc7e19da72b626a90c5a90a5638))
* **mailu:** stop mailu-clamav StatefulSet showing OutOfSync forever ([f8519f7](https://github.com/Pavliin/MyOwn/commit/f8519f74b6cc3f79a0c82c490fd596b356d584fd))

### Documentation

* **claude:** record tonight's Android/mail/selfHeal session ([68ebb70](https://github.com/Pavliin/MyOwn/commit/68ebb701d9f6854f15aebd5f25c301dc817652c8))
## [0.1.16](https://github.com/Pavliin/MyOwn/compare/v0.1.15...v0.1.16) (2026-09-07)

### Fonctionnalités

* **mailu:** enable admin API, add promotion and DKIM setup scripts ([f8a6edb](https://github.com/Pavliin/MyOwn/commit/f8a6edb0aaee9222bbdcac2a9068ce80957f1023))

### Correctifs

* **mail:** update the DKIM public key after a real key regeneration ([183b254](https://github.com/Pavliin/MyOwn/commit/183b25455509c54fb773dd94cd23e6cbd8f71008))

### Documentation

* add FairEmail Android setup to the user manual ([5d6bec1](https://github.com/Pavliin/MyOwn/commit/5d6bec1be263f1de708d7ee0c2e4e75399fc8e8f))
* record tonight's Mailu DKIM/admin/crash investigation ([82c68af](https://github.com/Pavliin/MyOwn/commit/82c68afd2db7a8111497b2aab9e46b5d9678d1fc))
## [0.1.15](https://github.com/Pavliin/MyOwn/compare/v0.1.14...v0.1.15) (2026-09-06)

### Fonctionnalités

* **mailu:** expose IMAP/SMTPS on the LAN for Android mail clients ([9981965](https://github.com/Pavliin/MyOwn/commit/99819651e198cb43589616c080c44bf878e642e7))
* publish the manuals as a MkDocs Material site on aide.offsystem.fr ([5ba11e7](https://github.com/Pavliin/MyOwn/commit/5ba11e796715270df5bbe0fcc9233658f3738d41))
* **scripts:** generate the family bookmarks file from the deployed domain ([f07e8e1](https://github.com/Pavliin/MyOwn/commit/f07e8e13810f18dff554dff17a8f53e4b557162a))

### Correctifs

* **docs:** actually host the bookmarks file instead of linking to a page about it ([885c3ac](https://github.com/Pavliin/MyOwn/commit/885c3ac446a1d579cf26ad8650f1bd7bb3b82dcc))
* **docs:** force a direct download on the bookmarks-file links ([573c3d3](https://github.com/Pavliin/MyOwn/commit/573c3d3dee9ed4bc3ac497747fdb5fc7a8202848))
* **docs:** stop mkdocs --strict from failing on a link outside docs_dir ([2f711e9](https://github.com/Pavliin/MyOwn/commit/2f711e9de5cf6137bc766fe678432f3a63c99515))

### Documentation

* **claude:** record why manuel-utilisateur.md's role changed ([8089f9d](https://github.com/Pavliin/MyOwn/commit/8089f9d8422d961245e2175e8d77e77d4c0bca67))
* document Android SSO/CalDAV findings from Phase 4 app validation ([345f077](https://github.com/Pavliin/MyOwn/commit/345f0770a42ae1b6665e314abbc93cd5ce722c3f)), references [dani-garcia/vaultwarden#4182](https://github.com/Pavliin/MyOwn/issues/4182)
* record the v0.1.14 release and mini PC re-pin ([23548a9](https://github.com/Pavliin/MyOwn/commit/23548a9b6e7b99e4a6f9dc74b667969ae2f64ad8)), closes [#143](https://github.com/Pavliin/MyOwn/issues/143)
* split manuel-utilisateur into family and admin manuals ([a1df35d](https://github.com/Pavliin/MyOwn/commit/a1df35dd28db6218d72636bbce1bb54e85ba4ba2))
## [0.1.14](https://github.com/Pavliin/MyOwn/compare/v0.1.13...v0.1.14) (2026-08-24)

### Correctifs

* **nextcloud:** correct the .well-known/carddav+caldav http:// redirect ([25e83d9](https://github.com/Pavliin/MyOwn/commit/25e83d9e180c4ff65ed6d38ef90aca087aafa50a))

### Documentation

* record the .well-known scheme fix and its real root cause ([4ed2d1a](https://github.com/Pavliin/MyOwn/commit/4ed2d1a))
* fix calendar event landing on the wrong Nextcloud account ([68352bf](https://github.com/Pavliin/MyOwn/commit/68352bf9678a3b2ad6c4dc2b65e435016f38f700))
* fix floating-time CalDAV event invisible in Nextcloud UI ([dac8ed3](https://github.com/Pavliin/MyOwn/commit/dac8ed395a9a6dc76ca5c2f375ad0f1548490d0c))
* fix stale release process, add GitHub Release step ([1af644e](https://github.com/Pavliin/MyOwn/commit/1af644e73786103a3cea8bb568d98225cb0d3d9b))
* flag the myown-*.local hostname ambiguity between dev and mini PC ([ed163f2](https://github.com/Pavliin/MyOwn/commit/ed163f2e8793e9b365f5d6daa5934b2fb10327b3))
* **installer:** trace secrets-push integration gap and sequencing risk ([db8ccd9](https://github.com/Pavliin/MyOwn/commit/db8ccd9d4b077219b4d9466914a937036da92800))
* **jellyfin:** record media-from-Nextcloud migration, fix stale backup docs ([195da09](https://github.com/Pavliin/MyOwn/commit/195da093a9bc858dec22ca9778a9cd2b1d1df37f))
* **jellyfin:** record real backup/restore validation ([0f1660f](https://github.com/Pavliin/MyOwn/commit/0f1660f57fb3ba145152375745ef1f31178037dd))
* **jellyfin:** record real deployment, inotify fix, and current status ([4624b25](https://github.com/Pavliin/MyOwn/commit/4624b258c8de43d1e8a135e6a0796b867bdf6383))
* **jellyfin:** record SSO setup, add reproducible setup script ([acbe3cd](https://github.com/Pavliin/MyOwn/commit/acbe3cda77031147e19abc6e5bbb34d13483ec1f))
* **jellyfin:** record the Authentik admin-group setup step ([2a362c7](https://github.com/Pavliin/MyOwn/commit/2a362c77a3f904455b8f75071fbe9b6ba1e86377))
* **materiel:** record OptiPlex purchase, note the rejected gaming PC ([8da40b6](https://github.com/Pavliin/MyOwn/commit/8da40b691d6ded252d134005b1a7e3877761eebf))
* note Element Web's room-join-by-alias UX gap ([f7e2eae](https://github.com/Pavliin/MyOwn/commit/f7e2eaebb8289748012821766a03206afe1725e8))
* note the trailing-newline secret bug found fixing Grafana too ([797f111](https://github.com/Pavliin/MyOwn/commit/797f111b68b8ef0bf1d1f86bfd63ea8900976865))
* pivot mail stack decision from Mailcow to Mailu ([48fda34](https://github.com/Pavliin/MyOwn/commit/48fda34410c5fb5dfdfdf3f114ebec5c074f568c))
* record cluster crash-loop incident, add resilience roadmap items ([063e153](https://github.com/Pavliin/MyOwn/commit/063e15355417b276c5ff07b3923ee2e0a3da4175))
* record domain/Let's Encrypt canary validation, update current state ([335cc3c](https://github.com/Pavliin/MyOwn/commit/335cc3c92ccd36386f6fa0b2a4f880fee099624d))
* record LiveKit TURN/external branching and account recovery ([8ac45b6](https://github.com/Pavliin/MyOwn/commit/8ac45b65f6dd24da3c40b947c9890b0e2fe4c05c))
* record Mailcow deployment research, refresh current state ([39fde74](https://github.com/Pavliin/MyOwn/commit/39fde746a2fbcc456bd38f769d34e336e3b18b50))
* record the .well-known scheme fix and its real root cause ([4ed2d1a](https://github.com/Pavliin/MyOwn/commit/4ed2d1a4b9e84bc0a8f27e94d99dd58a6b84cffa))
* record the first real Mailu SSO login and its two real bugs ([432f2da](https://github.com/Pavliin/MyOwn/commit/432f2da622b4ea2ba5f33f7a3ecb326d64c5ba95))
* record the full Mailu deployment and SSO validation ([89270e3](https://github.com/Pavliin/MyOwn/commit/89270e35cc1b3d056a4a556eb44f657f3febec9b))
* record the generalization pass and the Nextcloud permissions incident ([b0b7dff](https://github.com/Pavliin/MyOwn/commit/b0b7dff43b0648f17a4058538c75029f9c14845c))
* record the Mailu mini PC migration ([4988ddf](https://github.com/Pavliin/MyOwn/commit/4988ddf372665d9e493045e1e86fe509068c5012))
* record the Mailu Restic backup validation and two ArgoCD gotchas ([e3bc759](https://github.com/Pavliin/MyOwn/commit/e3bc759908beaa7a0c84abc0b500c3cf3c20b183))
* record the Nextcloud/Immich hostPath storage migration ([5d7ebe5](https://github.com/Pavliin/MyOwn/commit/5d7ebe5c8d571df1c2bbb606f25d0563394a5f9d))
* record the recovery-flow rebuild and rcmcarddav integration ([27949bb](https://github.com/Pavliin/MyOwn/commit/27949bbb1135ead87df24ad8dbff9f9708b84db1))
* record the shared media folder migration and its real bugs ([945e628](https://github.com/Pavliin/MyOwn/commit/945e628b3919850d2792db7a408d62b3ac1d171e))
* record the SSO migration and the ArgoCD selfHeal reversion incident ([d54a619](https://github.com/Pavliin/MyOwn/commit/d54a6199766fa4dc80fe44767a80831bd3d49021))
* record the Tuwunel server_name migration and federation validation ([a147bb9](https://github.com/Pavliin/MyOwn/commit/a147bb905dffa5578f8170d3a84f82824aa4a929))
* record the VPS façade provisioning, done in an untracked session ([0da8913](https://github.com/Pavliin/MyOwn/commit/0da891300a0ca1d21989b54365f59088e0763f32))
* record the VPS mail relay chantier, validated end-to-end ([4583912](https://github.com/Pavliin/MyOwn/commit/4583912e74f5fb4ac5986dd3caf03307099b9786))
* record the watchdog's real forced-outage validation ([a3a7909](https://github.com/Pavliin/MyOwn/commit/a3a7909dc52e0ae31abf2b8fd44bdeb2c986efdb))
* record two pre-existing dev-cluster outages found and fixed ([b587e6f](https://github.com/Pavliin/MyOwn/commit/b587e6fd8d30caf90b07ed6e580c6863c0da2811))
* refine roadmap and architecture for IA scope, ops, and pointers ([24a05e8](https://github.com/Pavliin/MyOwn/commit/24a05e8313c739b648eea8d8ece66296db637596))
* replace Conduwuit with Tuwunel across the docs ([84d2af5](https://github.com/Pavliin/MyOwn/commit/84d2af5d43902e9160263531c800246acee15a60))
* **roadmap:** add Jellyfin to Phase 3.5/4 ([6450984](https://github.com/Pavliin/MyOwn/commit/6450984065c2ed6bfa4d11460d91bfa4d9b4c5d9))
* **roadmap:** add Pi-hole/AdGuard Home to Phase 4 ([af971cd](https://github.com/Pavliin/MyOwn/commit/af971cdb8d06a98933accecc8365e38577aa2b06))
* **roadmap:** refine package-delivery idea toward Tasks, not Calendar ([1e38b56](https://github.com/Pavliin/MyOwn/commit/1e38b568030e8d071a2808ca8a05573ad2d227e1))
* specify decentralized update checks and the auto/manual choice ([c37eb0c](https://github.com/Pavliin/MyOwn/commit/c37eb0c44e8b3bcec05426c8f1999f5e6a5fc742))
* sync CLAUDE.md current state with v0.1.4 and post-release fixes ([0fe49bb](https://github.com/Pavliin/MyOwn/commit/0fe49bb70b596aeb065f7888d8d1fb1d82c33d87))
* validate the admin-account/Vaultwarden secrets model ([1a3caca](https://github.com/Pavliin/MyOwn/commit/1a3cacae246c38b8bf7c9b4625094f90dda156cb))
* validate the full mail-to-calendar pipeline end-to-end ([62880e2](https://github.com/Pavliin/MyOwn/commit/62880e28abfbc6744ed1d5011e47383e278546ad))
* **vision:** add location-aware AI assistant as long-term idea ([46c446a](https://github.com/Pavliin/MyOwn/commit/46c446af4db90bd44873b0dc618ffe51a4747ff8))
* **vision:** add two-stage public deployment strategy ([153c964](https://github.com/Pavliin/MyOwn/commit/153c9647bcea4a13a7a815e70ff0f8d29efae9f4))
* **vision:** compare Fediverse and Solid for the social network piste ([83763b2](https://github.com/Pavliin/MyOwn/commit/83763b259573a78f5ba6a284590b8d228be46e1c))
* **wireguard:** record real client handshake validation ([7a98119](https://github.com/Pavliin/MyOwn/commit/7a9811995a6e1ea45105a6d133cbdfd5d05b1115))
* **wireguard:** record real validation, commit encrypted server config ([6ac9d15](https://github.com/Pavliin/MyOwn/commit/6ac9d154b5f1f33c338792b8aa66dcd21398c0e4))
* write up the Nextcloud/Traefik WebDAV upload limit fixes ([947b635](https://github.com/Pavliin/MyOwn/commit/947b635e2ed3f38eb6ad9616a580f1516e877174)), references [#132](https://github.com/Pavliin/MyOwn/issues/132) [#133](https://github.com/Pavliin/MyOwn/issues/133)
## [0.1.13](https://github.com/Pavliin/MyOwn/compare/v0.1.12...v0.1.13) (2026-08-25)

Note : même bug que pour les releases précédentes — `commit-and-tag-version` a comparé par erreur contre `v0.1.2` au lieu de `v0.1.12` (`pin-release.sh` déplace les tags hors de l'ascendance de `master`) — section reconstruite manuellement avec les seuls commits réellement nouveaux depuis `v0.1.12`.

### Correctifs

* **mailu:** unblock rcmcarddav's HTTPS calls (snuffleupagus false positive) ([40e5a92](https://github.com/Pavliin/MyOwn/commit/40e5a92a61e5417fdc731729a691ec8523ad1f11))

### Documentation

* record the recovery-flow rebuild and rcmcarddav integration ([27949bb](https://github.com/Pavliin/MyOwn/commit/27949bbb1135ead87df24ad8dbff9f9708b84db1))
* sync CLAUDE.md current state with v0.1.4 and post-release fixes ([0fe49bb](https://github.com/Pavliin/MyOwn/commit/0fe49bb70b596aeb065f7888d8d1fb1d82c33d87))

## [0.1.12](https://github.com/Pavliin/MyOwn/compare/v0.1.11...v0.1.12) (2026-08-24)

Note : même bug que pour 0.1.10/0.1.11 — `commit-and-tag-version` a comparé par erreur contre `v0.1.2` au lieu de `v0.1.11` (`pin-release.sh` déplace les tags hors de l'ascendance de `master`) — section reconstruite manuellement avec les seuls commits réellement nouveaux depuis `v0.1.11`.

### Fonctionnalités

* **authentik:** add self-service recovery via TOTP ([ffdb26b](https://github.com/Pavliin/MyOwn/commit/ffdb26bc5dfdb511e5ae17cc7b03f6ee3c2662cf))

### Correctifs

* **authentik:** remove MFA requirement from normal login ([8dcbadb](https://github.com/Pavliin/MyOwn/commit/8dcbadb1aae5d928d74af2cb6a0a735f2a05ac85))

## [0.1.11](https://github.com/Pavliin/MyOwn/compare/v0.1.10...v0.1.11) (2026-08-24)

Note : `commit-and-tag-version` a de nouveau comparé par erreur contre `v0.1.2` au lieu de `v0.1.10` (même cause qu'en 0.1.10 : `pin-release.sh` déplace les tags hors de l'ascendance de `master`) — cette section a été reconstruite manuellement avec les seuls commits réellement nouveaux depuis `v0.1.10`.

### Fonctionnalités

* **mail:** add the mini PC as a wireguard-mail-relay peer ([6489d82](https://github.com/Pavliin/MyOwn/commit/6489d822b50d190122afba273c899f9f93ac0e9a))
* **mail:** retarget the VPS relay to the mini PC ([cf4025a](https://github.com/Pavliin/MyOwn/commit/cf4025a5a186929ecd879062fc5e5d0f96f6dafe))

### Correctifs

* **mailu:** fall back to the wildcard cert in mailu-cert-sync ([c2c78a2](https://github.com/Pavliin/MyOwn/commit/c2c78a2f0a9718632733a55d90f471c00a503598))
* **nextcloud:** remove the 1GiB Apache upload cap on WebDAV PUT ([bcbb5ce](https://github.com/Pavliin/MyOwn/commit/bcbb5ce094a72515c9f5ff236edf5f27945d1838))
* **traefik:** disable the default 60s readTimeout on the websecure entrypoint ([81da404](https://github.com/Pavliin/MyOwn/commit/81da404efeb5e1d06f508497cb8dab05a4f5e9c4))

### Documentation

* record the Mailu mini PC migration ([4988ddf](https://github.com/Pavliin/MyOwn/commit/4988ddf372665d9e493045e1e86fe509068c5012))
* write up the Nextcloud/Traefik WebDAV upload limit fixes ([947b635](https://github.com/Pavliin/MyOwn/commit/947b635e2ed3f38eb6ad9616a580f1516e877174)), references [#132](https://github.com/Pavliin/MyOwn/issues/132) [#133](https://github.com/Pavliin/MyOwn/issues/133)

## [0.1.10](https://github.com/Pavliin/MyOwn/compare/v0.1.9...v0.1.10) (2026-08-24)

Note : `commit-and-tag-version` a comparé par erreur contre `v0.1.2` au lieu de `v0.1.9` (les tags `v0.1.3`-`v0.1.9` ne sont plus des ancêtres de `master` depuis que `pin-release.sh` les déplace sur un commit jamais mergé) — cette section a été reconstruite manuellement avec les seuls commits réellement nouveaux depuis `v0.1.9`.

### Fonctionnalités

* **mail:** add Gandi DNS records for the VPS relay (A/MX/SPF/DKIM/DMARC) ([316eb91](https://github.com/Pavliin/MyOwn/commit/316eb916bf040a3138f6def82b07cd248171b541))
* **mail:** bootstrap dedicated WireGuard tunnel for VPS mail relay ([a075b83](https://github.com/Pavliin/MyOwn/commit/a075b835d93ad83c677cb59d4aae8c6476ec2181))
* **mail:** configure Postfix relay on the VPS façade ([9a894ad](https://github.com/Pavliin/MyOwn/commit/9a894ad3649f4eabbec078adc7b45bb054bf0245))
* **mail:** expose Mailu:25 to the VPS relay via a persistent port-forward ([38cbe8a](https://github.com/Pavliin/MyOwn/commit/38cbe8a0b17106dcb265de7cc550cfdd24287261))
* **mail:** route Mailu's outbound mail through the VPS relay ([43e4852](https://github.com/Pavliin/MyOwn/commit/43e48521c4cf7f00d55c4eeba3ac805f81b845b7))
* **mailu:** activate ForwardAuth SSO on the public Ingress ([5b38807](https://github.com/Pavliin/MyOwn/commit/5b388076e9b65bf12942e4e4dde377c9bb44ba7a))
* **mailu:** add base Mailu deployment ([8be8644](https://github.com/Pavliin/MyOwn/commit/8be8644ce1a3da629a332544a25290b5f8c895ec))
* **mailu:** add Restic backup CronJob ([eadaabe](https://github.com/Pavliin/MyOwn/commit/eadaabe6f699ada192e44e4540330c87dbefc3d1))
* **mailu:** make front's TLS cert and the SSO callback route reproducible ([4329b73](https://github.com/Pavliin/MyOwn/commit/4329b7366c14d81b155c8597bd8c8197ff0ba09d))
* **mailu:** prepare Authentik ForwardAuth SSO wiring ([ae81746](https://github.com/Pavliin/MyOwn/commit/ae817464dab24a02159ab7c6c9dcb4ab3ed0ddc6))

### Correctifs

* **mailu:** skip backend TLS verification for front's own certificate ([c3ee9d4](https://github.com/Pavliin/MyOwn/commit/c3ee9d45d1f9743ec1c470d335561f7e1c80e357))
* **mailu:** use Recreate strategy for postfix to avoid a rollout deadlock ([e301e7c](https://github.com/Pavliin/MyOwn/commit/e301e7c88f83070684d94c18087c3ba8edfb47f9))

### Documentation

* flag the myown-*.local hostname ambiguity between dev and mini PC ([ed163f2](https://github.com/Pavliin/MyOwn/commit/ed163f2e8793e9b365f5d6daa5934b2fb10327b3))
* pivot mail stack decision from Mailcow to Mailu ([48fda34](https://github.com/Pavliin/MyOwn/commit/48fda34410c5fb5dfdfdf3f114ebec5c074f568c))
* record Mailcow deployment research, refresh current state ([39fde74](https://github.com/Pavliin/MyOwn/commit/39fde746a2fbcc456bd38f769d34e336e3b18b50))
* record the full Mailu deployment and SSO validation ([89270e3](https://github.com/Pavliin/MyOwn/commit/89270e35cc1b3d056a4a556eb44f657f3febec9b))
* record the Mailu Restic backup validation and two ArgoCD gotchas ([e3bc759](https://github.com/Pavliin/MyOwn/commit/e3bc759908beaa7a0c84abc0b500c3cf3c20b183))
* record the VPS façade provisioning, done in an untracked session ([0da8913](https://github.com/Pavliin/MyOwn/commit/0da891300a0ca1d21989b54365f59088e0763f32))
* record the VPS mail relay chantier, validated end-to-end ([4583912](https://github.com/Pavliin/MyOwn/commit/4583912e74f5fb4ac5986dd3caf03307099b9786))
* record two pre-existing dev-cluster outages found and fixed ([b587e6f](https://github.com/Pavliin/MyOwn/commit/b587e6fd8d30caf90b07ed6e580c6863c0da2811))
## [0.1.9](https://github.com/Pavliin/MyOwn/compare/v0.1.8...v0.1.9) (2026-08-23)

### Fonctionnalités

* **tuwunel:** migrate server_name to offsystem.fr for real federation ([5f35e71](https://github.com/Pavliin/MyOwn/commit/5f35e71b90a044f1d2e1870f6ae4a59584bf67c2))

### Correctifs

* **tuwunel:** give the pod real IPv6 egress via hostNetwork ([0ad4356](https://github.com/Pavliin/MyOwn/commit/0ad43563e90061151b7c154d886c58a317c666d1))

### Documentation

* record the Tuwunel server_name migration and federation validation ([a147bb9](https://github.com/Pavliin/MyOwn/commit/a147bb905dffa5578f8170d3a84f82824aa4a929))

## [0.1.8](https://github.com/Pavliin/MyOwn/compare/v0.1.7...v0.1.8) (2026-08-23)

### Fonctionnalités

* **watchdog:** add host-level k3s auto-remediation watchdog ([4896a2c](https://github.com/Pavliin/MyOwn/commit/4896a2c1020821923b63f3b871b02cdc9d18db36))

### Correctifs

* **watchdog:** resolve sops's absolute path at install time ([6978c8e](https://github.com/Pavliin/MyOwn/commit/6978c8e49e46eca6d1269b4c47bcc7016fb83237))
* **watchdog:** resolve the real repo root at install time, not runtime ([20b38cd](https://github.com/Pavliin/MyOwn/commit/20b38cdfa54e77d75847b14d5b4ceb8e524a6e8b))
* **watchdog:** point sops at the real age key when running as root ([f345cf3](https://github.com/Pavliin/MyOwn/commit/f345cf35ff74dcceba83e9d104656524261ca9e0))

### Documentation

* record the watchdog's real forced-outage validation ([a3a7909](https://github.com/Pavliin/MyOwn/commit/a3a7909dc52e0ae31abf2b8fd44bdeb2c986efdb))

## [0.1.7](https://github.com/Pavliin/MyOwn/compare/v0.1.6...v0.1.7) (2026-08-22)

### Correctifs

* **livekit:** disable the chart's default TURN LoadBalancer Service ([e51daf6](https://github.com/Pavliin/MyOwn/commit/e51daf6462f0f37ab54be71fe1a5c85bf692ecb8))

## [0.1.6](https://github.com/Pavliin/MyOwn/compare/v0.1.5...v0.1.6) (2026-08-22)

### Fonctionnalités

* **authentik:** add account-recovery flow blueprint ([6db1511](https://github.com/Pavliin/MyOwn/commit/6db1511d3e81c994cec886294ce37721086b9319))
* **livekit:** sync LiveKit's TURN cert from Traefik's own ACME store ([05cb3c7](https://github.com/Pavliin/MyOwn/commit/05cb3c71646e22905043037ccd40fdd4c50a445c))

### Correctifs

* **livekit:** branch externally and add TURN ([270fedd](https://github.com/Pavliin/MyOwn/commit/270fedd9d022a95caeede1fdb53e52a854ce9e49))

### Documentation

* record LiveKit TURN/external branching and account recovery ([8ac45b6](https://github.com/Pavliin/MyOwn/commit/8ac45b65f6dd24da3c40b947c9890b0e2fe4c05c))

## [0.1.5](https://github.com/Pavliin/MyOwn/compare/v0.1.4...v0.1.5) (2026-08-22)

### Fonctionnalités

* **gitops:** generalize the domain/Let's Encrypt pattern to 8 more services ([f2c2018](https://github.com/Pavliin/MyOwn/commit/f2c201827d9c0c2687e64af5d250dfc144f37b1d))
* **sso:** migrate all 5 integrated services to the public hostnames ([d30f545](https://github.com/Pavliin/MyOwn/commit/d30f5458dea5ddec1bcf5a7ce555f08a811bd5e8))
* **traefik,dns:** real domain + Let's Encrypt via Gandi DNS-01, canary on Uptime Kuma ([6fc4081](https://github.com/Pavliin/MyOwn/commit/6fc4081405631b7b0b04f5991658f1a74bdadc95))

### Correctifs

* **authentik:** correct authentik-secrets YAML structure ([1f3cee6](https://github.com/Pavliin/MyOwn/commit/1f3cee659dd04274ba7bd21d7d3619f4233a94b8))
* **gandi-dyndns:** tighten schedule/TTL to cut IP-change exposure window ([0d7ebc4](https://github.com/Pavliin/MyOwn/commit/0d7ebc4913465c3c6a5a9ed06a76a46fdc9d90dd))
* **nextcloud:** backup CronJob referenced a PVC that no longer exists ([a9fec54](https://github.com/Pavliin/MyOwn/commit/a9fec54a1fa9180a67f88f4ef2e5e75e7ffbda65))

### Documentation

* record domain/Let's Encrypt canary validation, update current state ([335cc3c](https://github.com/Pavliin/MyOwn/commit/335cc3c92ccd36386f6fa0b2a4f880fee099624d))
* record the generalization pass and the Nextcloud permissions incident ([b0b7dff](https://github.com/Pavliin/MyOwn/commit/b0b7dff43b0648f17a4058538c75029f9c14845c))
* record the SSO migration and the ArgoCD selfHeal reversion incident ([d54a619](https://github.com/Pavliin/MyOwn/commit/d54a6199766fa4dc80fe44767a80831bd3d49021))

## [0.1.4](https://github.com/Pavliin/MyOwn/compare/v0.1.3...v0.1.4) (2026-08-20)

### Fonctionnalités

* **immich:** resize the library volume for real use (10Gi -> 300Gi) ([790bd70](https://github.com/Pavliin/MyOwn/commit/790bd70bcb55262bd4397ddd3ec14969a95ad64f))
* **nextcloud:** install groupfolders for shared family folders ([86213ef](https://github.com/Pavliin/MyOwn/commit/86213ef26baee700422d8d199905b7d62660854d))
* **ops:** complete first-boot account setup on the mini PC ([a776b21](https://github.com/Pavliin/MyOwn/commit/a776b21383e9ebcc8898258bce67f4adc8728a6f))
* **wireguard:** reinstall the admin VPN on the real mini PC ([4189403](https://github.com/Pavliin/MyOwn/commit/4189403a4f69e6ee7a1186a123f7b16824efc6c2))

### Correctifs

* **argocd:** pin a stable admin password ([0d2354b](https://github.com/Pavliin/MyOwn/commit/0d2354b4b54deb252e4bb056e6cee23921ea1581))
* **authentik:** pin a stable akadmin bootstrap password ([e271f1c](https://github.com/Pavliin/MyOwn/commit/e271f1c22ee02ee0cb03de61c20c7a3890ed1b4a))
* **jellyfin:** source media from the shared family folder, not admin ([bc2cbc0](https://github.com/Pavliin/MyOwn/commit/bc2cbc02903f876b1b9ca56c6f9356d13105df86))
* **monitoring:** pin a stable Grafana admin password ([1fa3029](https://github.com/Pavliin/MyOwn/commit/1fa3029fc3a2586c8944462f91de5443c074e5c0))

### Documentation

* correct the CronJob-Progressing root cause ([356bde9](https://github.com/Pavliin/MyOwn/commit/356bde93251d27472a103e20fe406cea3e129b6c))
* note the trailing-newline secret bug found fixing Grafana too ([797f111](https://github.com/Pavliin/MyOwn/commit/797f111b68b8ef0bf1d1f86bfd63ea8900976865))
* record the shared media folder migration and its real bugs ([945e628](https://github.com/Pavliin/MyOwn/commit/945e628b3919850d2792db7a408d62b3ac1d171e))

## [0.1.3](https://github.com/Pavliin/MyOwn/compare/v0.1.2...v0.1.3) (2026-08-20)

### Fonctionnalités

* **authentik:** add Restic backup pipeline ([008f79b](https://github.com/Pavliin/MyOwn/commit/008f79b83a24374052991c6fcd9cfa9e7ba662b0))
* **immich:** switch library storage to a fixed hostPath PV/PVC ([5dc85b8](https://github.com/Pavliin/MyOwn/commit/5dc85b8cf2f5847ce802d8d0edc772b0d6171b92))
* **jellyfin:** add Authentik OAuth2 blueprint ([d6f30d5](https://github.com/Pavliin/MyOwn/commit/d6f30d53db2233597790edffa7d6af78d14ed71f))
* **jellyfin:** add Restic backup for config and media PVCs ([c22cf36](https://github.com/Pavliin/MyOwn/commit/c22cf3635d26cbaea3e1db80655105098e5a34d2))
* **jellyfin:** add the Authentik login button to the login page ([c8c1437](https://github.com/Pavliin/MyOwn/commit/c8c1437a449a84a9c1ba78b0b1b63fee127cbe31))
* **jellyfin:** deploy bare via official jellyfin-helm chart ([19e0efc](https://github.com/Pavliin/MyOwn/commit/19e0efc07d185b7368ddaf2eb39672addc784e66))
* **jellyfin:** mount the Jellyfin Authentik blueprint secret ([9e3a3d4](https://github.com/Pavliin/MyOwn/commit/9e3a3d43e0a1bfa8e540a18810df50b0dd71e881))
* **jellyfin:** source media library from Nextcloud's own storage ([a256160](https://github.com/Pavliin/MyOwn/commit/a256160be6d2ae1806ddfc3b9f460bb3c886b7a1))
* **k3s:** expose Traefik on 8090/8453 for bare-metal deployments ([a0780e4](https://github.com/Pavliin/MyOwn/commit/a0780e44166441fff1e34323aae1a1001b29bf4e))
* **livekit:** deploy LiveKit SFU and lk-jwt-service for group calls ([9636f6a](https://github.com/Pavliin/MyOwn/commit/9636f6ae367769d4ca9e33c1a6e7b1a563e8f132))
* **monitoring:** alert Tuwunel room on service down/up via Uptime Kuma ([cee615f](https://github.com/Pavliin/MyOwn/commit/cee615f8122a365c36ff5034b4b0b00a081f1466)), references [#etat-du-systeme](https://github.com/Pavliin/MyOwn/issues/etat-du-systeme)
* **monitoring:** configure Uptime Kuma monitors and status page ([4ecca98](https://github.com/Pavliin/MyOwn/commit/4ecca98ec511f4cab055222abe537f933591673d))
* **nextcloud:** install Notes and Tasks apps ([17332bf](https://github.com/Pavliin/MyOwn/commit/17332bf53c52f698d7626c4af4b91b134027d759))
* **nextcloud:** switch file storage to a fixed hostPath ([995d2a2](https://github.com/Pavliin/MyOwn/commit/995d2a232d9b346b9407a04c9a19aec1c250b155))
* **ollama:** deploy Ollama and choose Qwen3 8B for mail triage ([10b0640](https://github.com/Pavliin/MyOwn/commit/10b064045af6d94751caa62bd817035d31654da0))
* **ops:** clarify ArgoCD sync philosophy, add announcement channel ([17ae44f](https://github.com/Pavliin/MyOwn/commit/17ae44f9ada030cbf52d11984cac55bca1c5a10a)), references [#etat-du-systeme](https://github.com/Pavliin/MyOwn/issues/etat-du-systeme)
* **tuwunel:** add Restic backup ([1ba65d4](https://github.com/Pavliin/MyOwn/commit/1ba65d4736a1873e6c4f9c26ba9193f9413a0bdb))
* **tuwunel:** advertise LiveKit SFU via well-known for MatrixRTC ([0b97d4c](https://github.com/Pavliin/MyOwn/commit/0b97d4cbe6815fc54a01a2e57299c61d99555753))
* **tuwunel:** deploy bare Tuwunel messaging server ([6d35b0e](https://github.com/Pavliin/MyOwn/commit/6d35b0ebb772dbd4682cbe5630f68d4d17516afc))
* **tuwunel:** wire up Authentik SSO ([7a41b9f](https://github.com/Pavliin/MyOwn/commit/7a41b9f75da0bbfcf0e5d6c9f1fa9d0d6a744ecb)), references [matrix-construct/tuwunel#340](https://github.com/Pavliin/MyOwn/issues/340) [matrix-construct/tuwunel#249](https://github.com/Pavliin/MyOwn/issues/249)
* **wireguard:** add host-level admin VPN bootstrap script ([7898111](https://github.com/Pavliin/MyOwn/commit/7898111fc7d61b2abe5971f4e60c0e45779e33f5))

### Correctifs

* **argocd:** add health check for Prometheus Operator CRDs ([d237cce](https://github.com/Pavliin/MyOwn/commit/d237cce0c53ab9538757c82f89a8852d899b4acb))
* **bootstrap:** route new services and mirror port 443 for federation ([3469df5](https://github.com/Pavliin/MyOwn/commit/3469df545dda8e29e54ccd619ece161254953979))
* **install:** correct namespace for the livekit-jwt mkcert secret ([bd51578](https://github.com/Pavliin/MyOwn/commit/bd51578675d4b3241ba555a6ab10bbd233b4c114))
* **installer:** wait for repo-server rollout after KSOPS patch ([7be392e](https://github.com/Pavliin/MyOwn/commit/7be392e04868f2c8d8bbd0ec701e7a367f456fd9))
* **jellyfin:** pin image tag to match the Authentik SSO plugin's ABI ([c9833d6](https://github.com/Pavliin/MyOwn/commit/c9833d61854c347b8d1bf1e449761c0f3a9a3325))
* **jellyfin:** work around host inotify limit with polling watcher ([33091cb](https://github.com/Pavliin/MyOwn/commit/33091cba63a7fa6dda4d787107652155c4dc6880))
* **nextcloud:** skip before-starting hook until Nextcloud is installed ([e8ff2cf](https://github.com/Pavliin/MyOwn/commit/e8ff2cf3890198e38b95034c4f641399e15f1670))
* **tuwunel:** move to HTTPS to fix SSO login ([560019f](https://github.com/Pavliin/MyOwn/commit/560019fa3a773931bd4d71d7469d028fd0496b29))
* **vision:** add blank lines around lists for markdownlint ([d0e2afb](https://github.com/Pavliin/MyOwn/commit/d0e2afb098c76f9f415a974136975a19e5f940a4))

### Documentation

* add mini PC sizing research and decisions ([b7c8f2a](https://github.com/Pavliin/MyOwn/commit/b7c8f2ac3bfea2143c728b1e837e1162ca880af5))
* capture Tuwunel deployment plan for session handoff ([f9c54e2](https://github.com/Pavliin/MyOwn/commit/f9c54e20bb692ba7c509f297e445987dc40db000))
* confirm Tuwunel SSO validated end-to-end ([b292059](https://github.com/Pavliin/MyOwn/commit/b292059f1d6924a1007f28ecd24f466dd902d2f2))
* design Phase 6 installer and admin-account model ([0491a54](https://github.com/Pavliin/MyOwn/commit/0491a54665fb5e2b0ae4c4913785c06c8eaf786c))
* document Authentik Restic backup and update current state ([a1bf052](https://github.com/Pavliin/MyOwn/commit/a1bf052a20ea9537c2e48f6719c84ce5add278e9))
* document LiveKit deployment and the two cluster recreations ([440e87d](https://github.com/Pavliin/MyOwn/commit/440e87db87a2247114ae8d85d9451a05d0dd1c82))
* document the mini PC's k3s bare-metal bootstrap ([08de7ea](https://github.com/Pavliin/MyOwn/commit/08de7eae8f129bd5436569e8586c0c51695816f1))
* fix calendar event landing on the wrong Nextcloud account ([68352bf](https://github.com/Pavliin/MyOwn/commit/68352bf9678a3b2ad6c4dc2b65e435016f38f700))
* fix floating-time CalDAV event invisible in Nextcloud UI ([dac8ed3](https://github.com/Pavliin/MyOwn/commit/dac8ed395a9a6dc76ca5c2f375ad0f1548490d0c))
* fix stale release process, add GitHub Release step ([1af644e](https://github.com/Pavliin/MyOwn/commit/1af644e73786103a3cea8bb568d98225cb0d3d9b))
* **installer:** trace secrets-push integration gap and sequencing risk ([db8ccd9](https://github.com/Pavliin/MyOwn/commit/db8ccd9d4b077219b4d9466914a937036da92800))
* **jellyfin:** record media-from-Nextcloud migration, fix stale backup docs ([195da09](https://github.com/Pavliin/MyOwn/commit/195da093a9bc858dec22ca9778a9cd2b1d1df37f))
* **jellyfin:** record real backup/restore validation ([0f1660f](https://github.com/Pavliin/MyOwn/commit/0f1660f57fb3ba145152375745ef1f31178037dd))
* **jellyfin:** record real deployment, inotify fix, and current status ([4624b25](https://github.com/Pavliin/MyOwn/commit/4624b258c8de43d1e8a135e6a0796b867bdf6383))
* **jellyfin:** record SSO setup, add reproducible setup script ([acbe3cd](https://github.com/Pavliin/MyOwn/commit/acbe3cda77031147e19abc6e5bbb34d13483ec1f))
* **jellyfin:** record the Authentik admin-group setup step ([2a362c7](https://github.com/Pavliin/MyOwn/commit/2a362c77a3f904455b8f75071fbe9b6ba1e86377))
* **materiel:** record OptiPlex purchase, note the rejected gaming PC ([8da40b6](https://github.com/Pavliin/MyOwn/commit/8da40b691d6ded252d134005b1a7e3877761eebf))
* note Element Web's room-join-by-alias UX gap ([f7e2eae](https://github.com/Pavliin/MyOwn/commit/f7e2eaebb8289748012821766a03206afe1725e8))
* record cluster crash-loop incident, add resilience roadmap items ([063e153](https://github.com/Pavliin/MyOwn/commit/063e15355417b276c5ff07b3923ee2e0a3da4175))
* record the Nextcloud/Immich hostPath storage migration ([5d7ebe5](https://github.com/Pavliin/MyOwn/commit/5d7ebe5c8d571df1c2bbb606f25d0563394a5f9d))
* refine roadmap and architecture for IA scope, ops, and pointers ([24a05e8](https://github.com/Pavliin/MyOwn/commit/24a05e8313c739b648eea8d8ece66296db637596))
* replace Conduwuit with Tuwunel across the docs ([84d2af5](https://github.com/Pavliin/MyOwn/commit/84d2af5d43902e9160263531c800246acee15a60))
* **roadmap:** add Jellyfin to Phase 3.5/4 ([6450984](https://github.com/Pavliin/MyOwn/commit/6450984065c2ed6bfa4d11460d91bfa4d9b4c5d9))
* **roadmap:** add Pi-hole/AdGuard Home to Phase 4 ([af971cd](https://github.com/Pavliin/MyOwn/commit/af971cdb8d06a98933accecc8365e38577aa2b06))
* **roadmap:** refine package-delivery idea toward Tasks, not Calendar ([1e38b56](https://github.com/Pavliin/MyOwn/commit/1e38b568030e8d071a2808ca8a05573ad2d227e1))
* specify decentralized update checks and the auto/manual choice ([c37eb0c](https://github.com/Pavliin/MyOwn/commit/c37eb0c44e8b3bcec05426c8f1999f5e6a5fc742))
* validate the admin-account/Vaultwarden secrets model ([1a3caca](https://github.com/Pavliin/MyOwn/commit/1a3cacae246c38b8bf7c9b4625094f90dda156cb))
* validate the full mail-to-calendar pipeline end-to-end ([62880e2](https://github.com/Pavliin/MyOwn/commit/62880e28abfbc6744ed1d5011e47383e278546ad))
* **vision:** add location-aware AI assistant as long-term idea ([46c446a](https://github.com/Pavliin/MyOwn/commit/46c446af4db90bd44873b0dc618ffe51a4747ff8))
* **vision:** add two-stage public deployment strategy ([153c964](https://github.com/Pavliin/MyOwn/commit/153c9647bcea4a13a7a815e70ff0f8d29efae9f4))
* **vision:** compare Fediverse and Solid for the social network piste ([83763b2](https://github.com/Pavliin/MyOwn/commit/83763b259573a78f5ba6a284590b8d228be46e1c))
* **wireguard:** record real client handshake validation ([7a98119](https://github.com/Pavliin/MyOwn/commit/7a9811995a6e1ea45105a6d133cbdfd5d05b1115))
* **wireguard:** record real validation, commit encrypted server config ([6ac9d15](https://github.com/Pavliin/MyOwn/commit/6ac9d154b5f1f33c338792b8aa66dcd21398c0e4))
## [0.1.2](https://github.com/Pavliin/MyOwn/compare/v0.1.1...v0.1.2) (2026-08-09)

### Fonctionnalités

* **immich:** deploy bare Immich (Phase 2) ([25b4264](https://github.com/Pavliin/MyOwn/commit/25b4264ace5be32acf0380c1720c3f8f0ab8b425))
* **immich:** extend Restic backup pipeline ([c9c857f](https://github.com/Pavliin/MyOwn/commit/c9c857f4fa846ba9a3a55db530058d2ffe6677a9))
* **immich:** integrate SSO with Authentik, zero manual config ([9fea77b](https://github.com/Pavliin/MyOwn/commit/9fea77bd672ee6125661bc63038f2e675ca062cc))
* **nextcloud:** deploy bare Nextcloud (Phase 2) ([c092200](https://github.com/Pavliin/MyOwn/commit/c0922003963d1bf9d6f5a52adda2383b39dc153d))
* **nextcloud:** disable native Photos app now that Immich exists ([924b205](https://github.com/Pavliin/MyOwn/commit/924b20583c64f5815a5624d0efe19bf45bb94dd0))
* **nextcloud:** extend Restic backup pipeline ([495f992](https://github.com/Pavliin/MyOwn/commit/495f99226d0b79654db51ad50317f3b28d6527da))
* **nextcloud:** install Calendar and Contacts apps ([8191736](https://github.com/Pavliin/MyOwn/commit/819173630a55fd5e2a35a0a20cfef3bc15099e7f))
* **nextcloud:** integrate SSO with Authentik ([a17a2ca](https://github.com/Pavliin/MyOwn/commit/a17a2cad4f6248a1d6af9ddb70a74a4e2a5d9a36))

### Correctifs

* **ci:** exclude generated CHANGELOG.md from markdownlint ([88119d7](https://github.com/Pavliin/MyOwn/commit/88119d7a17463b51354b1e705612e29d26e3cb88))
* **nextcloud:** allow OIDC discovery call, fix Redis session auth ([b0db8cc](https://github.com/Pavliin/MyOwn/commit/b0db8ccde4c3e7ad70d1cc06947859f3a87465e5))
* **nextcloud:** move to HTTPS — user_oidc refuses plain HTTP ([58f224a](https://github.com/Pavliin/MyOwn/commit/58f224ace3dd955fd6d59ec15c6702704a734577))
* **nextcloud:** run OIDC provider registration on every start, not just install ([7e456a5](https://github.com/Pavliin/MyOwn/commit/7e456a5d427deacd119f800d85c21e4958e5fefb))

### Documentation

* record Immich Restic backup as validated, Phase 2 complete ([ceda206](https://github.com/Pavliin/MyOwn/commit/ceda206d3d35c5ae6107973189d1e8901d88c163))
* record Immich SSO as validated end-to-end ([0edb9ff](https://github.com/Pavliin/MyOwn/commit/0edb9ff0f06cbe1bc75d0d90a74abf77cc3becb3))
* record Nextcloud Restic backup as validated end-to-end ([5b44f45](https://github.com/Pavliin/MyOwn/commit/5b44f45bc831713899b9e507544de0f4110ff60c))
* record Nextcloud SSO as validated end-to-end ([0a37e51](https://github.com/Pavliin/MyOwn/commit/0a37e5142111db31c14bc40adb83a53fb758f15c))
* **roadmap:** defer every mini-PC/domain-only item into Phase 4 ([0fa8403](https://github.com/Pavliin/MyOwn/commit/0fa8403d72525be5008c2aafd3ca540dc6c8867e))
## [0.1.1](https://github.com/Pavliin/MyOwn/compare/v0.1.0...v0.1.1) (2026-08-08)

### Fonctionnalités

* deploy Vaultwarden (Phase 1) ([28df072](https://github.com/Pavliin/MyOwn/commit/28df072c0b1ef65f1783df7b00e37fa38ec1cb96))
* enable TLS on Vaultwarden ingress ([aed6135](https://github.com/Pavliin/MyOwn/commit/aed6135f08f25bcfe373828d2696ba54d7d30bf6))
* integrate Vaultwarden SSO with Authentik ([2ed050c](https://github.com/Pavliin/MyOwn/commit/2ed050cfda0f52b0a35e260d3991f200bbdbb4ed))
* **vaultwarden:** add Restic backup pipeline ([f35b750](https://github.com/Pavliin/MyOwn/commit/f35b7501e99eb21ed60878d759b407d9f6551ccd))

### Correctifs

* add trailing slash to Vaultwarden SSO authority ([5734536](https://github.com/Pavliin/MyOwn/commit/5734536aa084298f60639d00526dd83587651a56))
* broaden StatefulSet ignoreDifferences, document Vaultwarden ([80745e8](https://github.com/Pavliin/MyOwn/commit/80745e8be17f9bb8bd940af39c710af33b012263))
* custom email scope mapping with email_verified true ([530c38b](https://github.com/Pavliin/MyOwn/commit/530c38b58b5afc04fc1141c4ea6c2dbdc9ede3ef))
* enable authorization_code grant type on Vaultwarden provider ([a25f996](https://github.com/Pavliin/MyOwn/commit/a25f996cda3dd4ba6b1e427a4b48c512a4ef6376))
* ignore email_verified claim for SSO, revert debug logging ([db986ab](https://github.com/Pavliin/MyOwn/commit/db986abb46ded9d89464cc42af295b5ee42b5270))
* ignore StatefulSet volumeClaimTemplates status drift ([492a33b](https://github.com/Pavliin/MyOwn/commit/492a33bd15aa1f3d6e88671a72c3a538786e6c3c))
* set Vaultwarden DOMAIN, correct real redirect_uri ([7ab14e2](https://github.com/Pavliin/MyOwn/commit/7ab14e29ed184b72aaa037c78cefaad52e9455f9))

### Documentation

* document the mkcert + snap browser + Chrome Root Store saga ([ef55e8a](https://github.com/Pavliin/MyOwn/commit/ef55e8a1a378543600e48d9e59c342a923ac601a))
* document TLS/secure-context requirement and sync quirk ([4095425](https://github.com/Pavliin/MyOwn/commit/40954258286f15f90e70de922fec1296671e6de4))
* document Vaultwarden/Authentik SSO integration ([a819477](https://github.com/Pavliin/MyOwn/commit/a819477b1749d1af2c990bca31f8078266f8eb6e))
* full writeup of the Vaultwarden/Authentik SSO debugging session ([2676f64](https://github.com/Pavliin/MyOwn/commit/2676f64a11234a88f5676c1e6499e06c3bde03bc))
* record Restic backup pipeline as-built and update project state ([8227a54](https://github.com/Pavliin/MyOwn/commit/8227a54ca885bab7b5ec09ca1d428d7c7cc07b70))
* turn CLAUDE.md's Current state into a session hand-off pointer ([d041571](https://github.com/Pavliin/MyOwn/commit/d041571860892fd37d987ee4994711d29fa664aa))
## 0.1.0 (2026-08-07)

### Fonctionnalités

* add monitoring stack (kube-prometheus-stack + Uptime Kuma) ([ece6f16](https://github.com/Pavliin/MyOwn/commit/ece6f168b4d20060f67af41d7f1f6a5ef38f8368))
* deploy Authentik with GitOps-native secret decryption (KSOPS) ([e3e6a77](https://github.com/Pavliin/MyOwn/commit/e3e6a7787b897e534c5b04e3edf6577ac9b680b7))
* expose ArgoCD via a fixed local hostname ([6c24bac](https://github.com/Pavliin/MyOwn/commit/6c24bac82f29d7bdabdc68c2482b311d9069de01))
* scaffold GitOps app-of-apps structure ([11d9c99](https://github.com/Pavliin/MyOwn/commit/11d9c997046ae4a0a106f8228b093fb8e7235db3))

### Correctifs

* add missing PostgreSQL connection fields to Authentik secret ([b0a507e](https://github.com/Pavliin/MyOwn/commit/b0a507e88d400748d3ebb46d38ac565acbc09402))
* **ci:** resolve commitlint action permissions and config path ([09d30cc](https://github.com/Pavliin/MyOwn/commit/09d30ccfb398dc2f0a9174bac761a9cf8a5cd2e8))
* stop monitoring Application fighting ArgoCD self-heal ([5c28f67](https://github.com/Pavliin/MyOwn/commit/5c28f67c81a0bfe49b53b3698a688bf9b4572395))

### Documentation

* add living technical notes, install manual, and user manual ([2e65f57](https://github.com/Pavliin/MyOwn/commit/2e65f57e0e95cfe48ecc57abab42999259c0b69f))
* correct merge method — rebase-merge rejected under signed commits ([04cfdad](https://github.com/Pavliin/MyOwn/commit/04cfdad22e1044b12a4d79e0556a0e047b62fce9))
* document branch protection and commit signing setup ([127d4c5](https://github.com/Pavliin/MyOwn/commit/127d4c540217c9535e81d53f98377fd69ec189ad))
* fix markdownlint formatting violations ([79a539e](https://github.com/Pavliin/MyOwn/commit/79a539ec99b6766acbf2c8845fcd41ef7ca404d7))
