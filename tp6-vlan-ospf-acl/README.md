# TP 6 : réseau d'entreprise segmenté (VLAN, OSPF, ACL, SSH) sous Packet Tracer

Réseau de deux sites, construit et validé sous Cisco Packet Tracer : segmentation en VLAN, routage inter-VLAN, DHCP sur routeur, interconnexion en OSPF, filtrage par ACL et administration sécurisée en SSH.

Ce TP fait partie d'une série de TP d'administration systèmes et réseaux (Linux et Cisco) réalisée dans le cadre de ma Licence professionnelle ADSILLH à l'Université de Bordeaux.

## Objectifs

- Segmenter un réseau par service avec des **VLAN** et les transporter par **trunk 802.1Q**
- Router entre les VLAN avec un **router-on-a-stick**
- Distribuer les adresses avec un **serveur DHCP sur le routeur**
- Interconnecter deux sites avec **OSPF** (area 0)
- Filtrer le trafic avec des **ACL** standard et étendues
- Sécuriser l'administration (**SSH v2**, listes d'accès sur les lignes VTY) et les ports des switchs (**port-security**, BPDU guard)

## Topologie

```
 PC-Dir  ─┐                                                      
 PC-Cpt1 ─┴─ SW1 ══ trunk ══ SW2 ─┬─ PC-Info                     
              ║ Gi0/1             └─ PC-Cpt2                     
              ║ trunk                                            
         G0/0 ║ (sous-interfaces)                                
             [R1] G0/1 ── 10.0.0.0/30 ── G0/0 [R2] G0/1 ── Serveur
                                                          172.16.0.0/24
```

Matériel simulé : 2 routeurs 2911, 2 switchs 2960, 4 PC et 1 serveur.

## Plan d'adressage

| Réseau | VLAN | Adresse | Passerelle |
|---|---|---|---|
| Direction | 10 | 192.168.10.0/24 | 192.168.10.1 |
| Comptabilité | 20 | 192.168.20.0/24 | 192.168.20.1 |
| Informatique | 30 | 192.168.30.0/24 | 192.168.30.1 |
| Administration | 99 (natif) | 192.168.99.0/24 | R1 `.1`, SW1 `.11`, SW2 `.12` |
| Liaison R1 - R2 | n/a | 10.0.0.0/30 | R1 `.1`, R2 `.2` |
| Site distant | n/a | 172.16.0.0/24 | R2 `.1`, serveur `.10` |

## Réalisation

1. **VLAN et trunks** : VLAN 10, 20, 30 et 99 sur les deux switchs. Trunks 802.1Q avec VLAN natif 99, VLAN autorisés limités et DTP désactivé (`switchport nonegotiate`).
2. **Routage inter-VLAN** : une sous-interface par VLAN sur `G0/0` de R1, avec `encapsulation dot1Q`.
3. **DHCP** : un pool par VLAN sur R1, avec exclusion des 20 premières adresses de chaque réseau.
4. **OSPF** : R1 et R2 en area 0, `passive-interface` sur toutes les interfaces qui portent des utilisateurs.
5. **ACL** :
   - `COMPTA-ENTRANT` (sur `G0/0.20`) : interdit la Comptabilité vers la Direction
   - `VERS-SERVEUR` (sur `G0/1` de R2) : seuls HTTP, DNS et ping sont autorisés vers le serveur
6. **Administration** : SSH v2 sur R1, R2, SW1 et SW2, authentification locale, accès limité par `access-class` (VLAN 30 et VLAN 99), `exec-timeout`, bannière.
7. **Ports des switchs** : port-security avec adresse MAC sticky, BPDU guard, ports inutilisés en `shutdown`.

## Validation

| Test | Résultat attendu |
|---|---|
| `show interfaces trunk` (SW1, SW2) | trunks `802.1q`, natif 99, VLAN `10,20,30,99` |
| `show ip dhcp binding` (R1) | une adresse par PC, à partir de `.21` |
| Ping entre deux VLAN | réussi, sauf Comptabilité vers Direction |
| `show ip ospf neighbor` (R1, R2) | voisin en état `FULL` |
| `show ip route ospf` | routes `O` vers `172.16.0.0/24` et les LAN |
| Navigateur web d'un PC vers le serveur | page affichée |
| `ssh -l junior 192.168.30.1` depuis PC-Info | réussi |
| Même commande depuis PC-Cpt1 | refusée par l'ACL |
| `show port-security interface fa0/1` | `Secure-up`, mode `Restrict` |

## Difficultés rencontrées

- **Mauvais port de trunk** : le routeur était câblé sur un port d'accès du switch. `show cdp neighbors` a permis de voir le port réel et de corriger.
- **Commandes en mode utilisateur** : `SW1>` refuse la configuration, il faut `enable` puis `configure terminal`.
- **`crypto key generate rsa modulus 2048` refusé** : la syntaxe acceptée est `crypto key generate rsa general-keys modulus 2048`.
- **Adjacence OSPF bloquée d'un seul côté** : R1 voyait R2 en `FULL`, pas l'inverse. Un redémarrage de Packet Tracer a rétabli l'état, la configuration étant correcte.
- **Ordre de suppression d'une ACL** : on l'applique à la nouvelle liste avant de supprimer l'ancienne, sinon les lignes VTY pointent vers une liste inexistante.

## Contenu du dépôt

```
.
├── README.md
└── configs/
    ├── R1.txt
    ├── R2.txt
    ├── SW1.txt
    └── SW2.txt
```

Les configurations sont condensées (lignes vides retirées, ports inutilisés regroupés). Les mots de passe chiffrés (`secret 5`) sont masqués. Le fichier Packet Tracer n'est pas publié, car il contient les empreintes des mots de passe.

## Compétences mobilisées

VLAN · 802.1Q · router-on-a-stick · DHCP · OSPF · ACL · SSH · port-security · diagnostic réseau couche par couche
