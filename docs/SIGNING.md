# Release identities · 0.2.8 (20)

| Edition | App ID prefix | SHA-256 signing certificate |
|---|---|---|
| Owner | com.thepit.zeddybase.standalone | c8139a23f7c90f7a2790762ea7d08aab07d6e4b39916acece5c7bd48a9df0175 |
| GitHub | com.thepit.zeddybase.community | d3b431d5739490addb5de60a7804d52ebec47d48620d1c6aa34faefe4ff1eccf |

Append .pet for MyZeddy and .school for Workshop. Check each with apksigner verify --print-certs. Both members of a pair must use the corresponding certificate. Signing keys stay outside GitHub. Back up before updating. An update must retain both ID and certificate and increase the version code.
