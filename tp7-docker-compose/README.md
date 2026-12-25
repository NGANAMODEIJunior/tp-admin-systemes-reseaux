# TP 7 : conteneurisation avec Docker et Docker Compose

Conteneurisation d'une application Python et déploiement avec Docker Compose derrière un reverse proxy Nginx en HTTPS, sur un serveur Debian 12 protégé par un pare-feu nftables.

Ce TP prolonge le TP 5 (Nginx, TLS et CA interne) : l'application et le proxy, installés auparavant directement sur les machines, tournent maintenant en conteneurs.

## Objectifs

- Installer Docker depuis le dépôt officiel et limiter la taille des logs
- Lancer, inspecter et nettoyer des conteneurs ; distinguer volumes et bind mounts
- Écrire un `Dockerfile` : couches, utilisateur non root, `HEALTHCHECK`
- Orchestrer plusieurs services avec **Docker Compose** : réseaux, `depends_on`, politiques de redémarrage
- Isoler l'application sur un réseau **interne**, sans accès à Internet ni port publié
- Faire cohabiter Docker et un pare-feu **nftables** en `policy drop`

## Architecture

```
 cli-debian ──HTTPS 443──► debianSVR
                           ┌───────────────────────────────────────────┐
                           │ conteneur proxy (Nginx)                   │
                           │   réseau frontend ◄── ports 80 et 443     │
                           │   réseau backend (interne) ──┐            │
                           │                              ▼            │
                           │ conteneur app (Python, port 8080)         │
                           │   aucun port publié                       │
                           └───────────────────────────────────────────┘
```

| Élément | Rôle |
|---|---|
| `debianSVR` | serveur Debian 12 : Docker, nftables, DNS BIND9 du TP 4 |
| `cli-debian` | client du LAN (10.10.10.50), qui fait confiance à la CA interne |
| `proxy` | Nginx, terminaison TLS, redirection HTTP vers HTTPS, reverse proxy |
| `app` | application Python, utilisateur non root, joignable seulement par `proxy` |

## Réalisation

1. **Installation** : dépôt officiel Docker (Compose v2 inclus), logs limités à 3 fichiers de 10 Mo (`hote/daemon.json`).
2. **Premiers conteneurs** : `run`, `logs`, `exec`, `inspect`, `stats`, volumes nommés et bind mount en lecture seule.
3. **Pare-feu** : les ports publiés passent par la chaîne `forward` (DNAT), pas par `input`. Règles ajoutées dans `hote/nftables-forward-docker.nft`.
4. **Image** : `Dockerfile` basé sur `python:3.12-slim`, utilisateur `appuser` (uid 10001), `HEALTHCHECK` intégré.
5. **Compose** : deux services, réseau `backend` en `internal: true`, démarrage du proxy conditionné à l'état `healthy` de l'application.
6. **Persistance** : `restart: unless-stopped`, redémarrage automatique au boot.

## Validation

| Test | Résultat attendu |
|---|---|
| `docker compose ps` | `app` en `(healthy)`, `proxy` en `Up` |
| `curl -I http://app.lab.home.arpa` (depuis cli-debian) | `301` vers HTTPS |
| `curl https://app.lab.home.arpa` | page du backend, certificat reconnu |
| En-tête `X-Forwarded-For` dans la réponse | IP réelle du client (`10.10.10.50`) |
| `docker network inspect lab-docker_backend` | `Internal: true` |
| Accès Internet depuis `app` | refusé (réseau interne) |
| `curl http://10.10.10.1:8080` | échoue : l'application n'est pas publiée |
| `kill -9` du processus de `app` depuis l'hôte | conteneur relancé, `RestartCount` à 1 |
| Redémarrage du serveur | les deux services repartent seuls |

## Difficultés rencontrées

- **`Unable to enable DNAT rule ... No chain/target/match by that name`** : le `flush ruleset` de nftables efface les chaînes créées par Docker. Solution : redémarrer Docker après nftables, rendu automatique par un drop-in systemd `PartOf=nftables.service` (`hote/docker-nftables.conf`).
- **Fichiers collés dans `vi` décalés en escalier** (`yaml: mapping values are not allowed`, puis `IndentationError` dans `app.py`) : l'indentation automatique s'ajoute au texte collé. Solution : `:set paste` avant de coller, ou écrire le fichier avec `cat <<'EOF'`, puis valider avec `docker compose config` et `python3 -m py_compile`.
- **Conteneur non relancé après `docker kill`** : Docker considère `docker stop` et `docker kill` comme des arrêts volontaires, que `unless-stopped` ne relance pas, même après un reboot. Nginx plantait alors en boucle (`host not found in upstream "app"`). Pour tester la résilience, il faut tuer le processus depuis l'hôte.
- **`Could not resolve host` depuis le serveur** : `debianSVR` n'utilise pas son propre BIND. Les tests se font depuis `cli-debian`, ou avec `curl --resolve`.

## Contenu du dossier

```
tp7-docker-compose/
├── README.md
├── lab-docker/                       # /opt/lab-docker sur debianSVR
│   ├── compose.yaml
│   ├── app/
│   │   ├── app.py
│   │   ├── Dockerfile
│   │   └── .dockerignore
│   └── nginx/
│       └── default.conf
└── hote/
    ├── daemon.json                   # /etc/docker/daemon.json
    ├── docker-nftables.conf          # /etc/systemd/system/docker.service.d/nftables.conf
    └── nftables-forward-docker.nft   # extrait de /etc/nftables.conf
```

Le certificat et sa clé privée (CA interne du TP 5) restent sur le serveur et ne sont pas publiés : `compose.yaml` les monte en lecture seule depuis `/etc/ssl`.

## Compétences mobilisées

Docker · Dockerfile · Docker Compose · réseaux Docker · healthcheck · reverse proxy Nginx · TLS · nftables · systemd · diagnostic
