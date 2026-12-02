# Metro Bank — ຄູ່ມືຕິດຕັ້ງສຳລັບຜູ້ຮຽນ

**ທະນາຄານ ເມໂທ** ເປັນເວັບອິນເຕີເນັດແບັງຄິ້ງສົມມຸດ ສຳລັບໃຊ້ຝຶກຫັດໃນຫ້ອງຮຽນ
ຄູ່ມືນີ້ຈະພາທ່ານຕິດຕັ້ງ ແລະ ແລ່ນມັນຢູ່ໃນເຄື່ອງຂອງທ່ານເອງ

*Metro Bank is a simulated internet banking site used for classroom practice.
This guide walks you through running it on your own machine.*

> ### ⚠️ ຄຳເຕືອນ / WARNING
>
> ແອັບນີ້ມີຊ່ອງໂຫວ່ດ້ານຄວາມປອດໄພຢູ່**ໂດຍເຈຕະນາ**
> ໃຫ້ແລ່ນຢູ່ໃນເຄື່ອງຂອງທ່ານເອງເທົ່ານັ້ນ **ຫ້າມນຳຂຶ້ນ internet**
> ແລະ ຫ້າມນຳເຕັກນິກທີ່ຮຽນໄປໃຊ້ກັບລະບົບທີ່ທ່ານບໍ່ມີສິດ
>
> *This app is intentionally insecure. Run it on your own machine only, never on
> the internet, and never use these techniques on systems you don't own.*

---

## 1 · ສິ່ງທີ່ຕ້ອງມີກ່ອນ / Before you start

| | ຕ້ອງການ / Required |
|---|---|
| ລະບົບປະຕິບັດການ / OS | Windows 10/11, macOS ຫຼື Linux |
| RAM | 8 GB ຂຶ້ນໄປ / or more |
| ພື້ນທີ່ດິສ / Disk space | ວ່າງ 3 GB ຂຶ້ນໄປ / at least 3 GB free |
| ອິນເຕີເນັດ / Internet | ຕ້ອງມີຕອນຕິດຕັ້ງ ແລະ ຕອນ build ຄັ້ງທຳອິດ |

> **ສຳຄັນ / Important:** ຕ້ອງດາວໂຫລດປະມານ **400 MB** ທັງໝົດ
> (image ຖານຂໍ້ມູນ 221 MB + ສ່ວນທີ່ build ເອງ ~150 MB)
> ແນະນຳໃຫ້ເຮັດຢູ່ບ້ານ ຫຼື ບ່ອນທີ່ອິນເຕີເນັດໄວ **ກ່ອນວັນຮຽນ**
>
> *About 400 MB total. Do this at home before class day.*

---

## 2 · ຕິດຕັ້ງ Docker Desktop

### Windows

1. ດາວໂຫລດຈາກ <https://www.docker.com/products/docker-desktop/>
2. ແລ່ນຕົວຕິດຕັ້ງ ແລະ ເລືອກ **Use WSL 2 instead of Hyper-V** (ຄ່າເລີ່ມຕົ້ນ)
3. ຣີສະຕາດເຄື່ອງ / restart your computer
4. ເປີດ Docker Desktop ແລະ **ລໍຖ້າໃຫ້ໄອຄອນຮູບປາວານຢຸດນິ່ງ** (ຄັ້ງທຳອິດໃຊ້ 1-2 ນາທີ)

ຖ້າ Windows ຟ້ອງວ່າ WSL ບໍ່ມີ ເປີດ PowerShell ແລ້ວແລ່ນ:

```powershell
wsl --install
```

ແລ້ວຣີສະຕາດເຄື່ອງ ຈາກນັ້ນເປີດ Docker Desktop ອີກຄັ້ງ

### macOS

ດາວໂຫລດໄຟລ໌ `.dmg` ທີ່ຕົງກັບຊິບຂອງເຄື່ອງ (Apple silicon ຫຼື Intel) ແລ້ວລາກເຂົ້າ Applications

### ກວດວ່າ Docker ພ້ອມໃຊ້ແລ້ວ / Check Docker is ready

ເປີດ **PowerShell** (Windows) ຫຼື **Terminal** (macOS/Linux) ແລ້ວແລ່ນ:

```powershell
docker version
```

ຖ້າເຫັນທັງສ່ວນ `Client:` ແລະ `Server:` ຂຶ້ນມາ ແປວ່າພ້ອມແລ້ວ
ຖ້າຂຶ້ນ error ວ່າຕໍ່ບໍ່ໄດ້ ແປວ່າ Docker Desktop ຍັງບໍ່ເປີດ — ໃຫ້ເປີດແລ້ວລໍຖ້າກ່ອນ

---

## 3 · ດາວໂຫລດໂປຣເຈັກ / Get the project

### ວິທີ ກ — ໃຊ້ git (ແນະນຳ)

```powershell
git clone https://github.com/nankehang/CY4IT-student.git
cd CY4IT-student
```

### ວິທີ ຂ — ດາວໂຫລດເປັນ ZIP

ກົດປຸ່ມສີຂຽວ **Code** ▸ **Download ZIP** ຢູ່ໜ້າ GitHub
ແລ້ວແກະໄຟລ໌ອອກ ຈາກນັ້ນ `cd` ເຂົ້າໄປໃນໂຟລເດີທີ່ແກະໄດ້

---

## 4 · ດາວໂຫລດ image ຂອງຖານຂໍ້ມູນ / Get the database image

ຖານຂໍ້ມູນມາເປັນໄຟລ໌ image ທີ່ມີຂໍ້ມູນທະນາຄານຕິດມາແລ້ວ (ປະມານ **221 MB**)
ຕ້ອງໂຫລດເຂົ້າ Docker ກ່ອນ **ເຮັດຄັ້ງດຽວ**

### ວິທີ ກ — ດາວໂຫລດດ້ວຍ gh (ແນະນຳ)

ຕິດຕັ້ງ GitHub CLI ຈາກ <https://cli.github.com/> ແລ້ວ:

```powershell
gh auth login
gh release download db-1.1 --repo nankehang/CY4IT-student --pattern "*.tar.gz"
docker load -i cy4it-db-1.1.tar.gz
```

### ວິທີ ຂ — ຜູ້ສອນແຈກໄຟລ໌ໃຫ້ (USB / Drive)

ວາງໄຟລ໌ `cy4it-db-1.1.tar.gz` ໄວ້ໃນໂຟລເດີຂອງໂປຣເຈັກ ແລ້ວ:

```powershell
docker load -i cy4it-db-1.1.tar.gz
```

### ກວດວ່າໂຫລດສຳເລັດ / Check it loaded

```powershell
docker image ls cy4it-db
```

ຕ້ອງເຫັນ:

```
REPOSITORY   TAG   SIZE
cy4it-db     1.1   1.09GB
```

ຖ້າບໍ່ເຫັນແຖວນີ້ **ຢ່າໄປຂັ້ນຕໍ່ໄປ** — ຂັ້ນຕໍ່ໄປຈະລົ້ມທັນທີ

---

## 5 · ສ້າງ ແລະ ແລ່ນ / Build and run

ຢູ່ໃນໂຟລເດີຂອງໂປຣເຈັກ ແລ່ນຄຳສັ່ງດຽວນີ້:

```powershell
docker compose up -d --build
```

ຄຳສັ່ງນີ້ຈະ:

1. **build** ຕົວເວັບຈາກ source ທີ່ຢູ່ໃນໂຟລເດີ `app/` — ຂັ້ນຕອນນີ້ແມ່ນທ່ານສ້າງເອງ
   (ດາວໂຫລດ Python + Flask ປະມານ 150 MB)
2. ໃຊ້ image ຖານຂໍ້ມູນທີ່ທ່ານ load ໄວ້ໃນຂັ້ນຕອນທີ 4
3. ເປີດທັງສອງ container ຂຶ້ນມາ

ຄັ້ງທຳອິດໃຊ້ເວລາ **2-5 ນາທີ** ຄັ້ງຕໍ່ໄປໃຊ້ບໍ່ເຖິງ 30 ວິນາທີ

---

## 6 · ກວດວ່າໃຊ້ໄດ້ແລ້ວ / Verify it works

```powershell
docker compose ps
```

ຕ້ອງເຫັນ **ສອງແຖວ** ແລະ ທັງສອງເປັນ `Up`:

```
NAME        STATUS                   PORTS
metrobank-db   Up (healthy)          3306/tcp
metrobank-web  Up                    0.0.0.0:8080->5000/tcp
```

ຈາກນັ້ນເປີດ browser ໄປທີ່:

### 👉 <http://localhost:8080>

ຕ້ອງເຫັນໜ້າ **ເຂົ້າສູ່ລະບົບ** ຂອງທະນາຄານຂຶ້ນມາ — ຖ້າເຫັນແລ້ວ ຖືວ່າຕິດຕັ້ງສຳເລັດ ✅

> ຜູ້ສອນຈະອະທິບາຍວິທີເຂົ້າສູ່ລະບົບໃນຫ້ອງຮຽນ
> *Your instructor will explain how to sign in during class.*

---

## 7 · ຄຳສັ່ງທີ່ຕ້ອງຮູ້ / Commands you need

| ຄຳສັ່ງ / Command | ເຮັດຫຍັງ / What it does |
|---|---|
| `docker compose up -d` | ເປີດລະບົບ / start |
| `docker compose ps` | ເບິ່ງສະຖານະ / check status |
| `docker compose logs web` | ອ່ານ log ຂອງຕົວເວັບ / read web logs |
| `docker compose restart web` | ຣີສະຕາດຕົວເວັບ / restart web |
| `docker compose down` | ຢຸດລະບົບ (ຂໍ້ມູນຍັງຢູ່) / stop, data kept |
| `docker compose down -v` | ຢຸດ ແລະ **ລຶບຂໍ້ມູນ** ກັບໄປເປັນຄ່າເລີ່ມຕົ້ນ / reset everything |

### ຢາກເລີ່ມໃໝ່ຕັ້ງແຕ່ຕົ້ນ / To start over

ຖ້າທ່ານແກ້ຂໍ້ມູນໄປຫຼາຍແລ້ວຢາກໄດ້ຂໍ້ມູນເດີມຄືນ:

```powershell
docker compose down -v
docker compose up -d
```

ລໍຖ້າ 30 ວິນາທີ ຂໍ້ມູນຈະກັບມາຄືເກົ່າທັງໝົດ

---

## 8 · ແກ້ບັນຫາ / Troubleshooting

### `docker: command not found` ຫຼື ຕໍ່ engine ບໍ່ໄດ້

Docker Desktop ຍັງບໍ່ເປີດ — ເປີດມັນແລ້ວ **ລໍຖ້າໃຫ້ໄອຄອນປາວານຢຸດນິ່ງ** ກ່ອນພິມຄຳສັ່ງ

### `port is already allocated` ຫຼື `address already in use`

ມີໂປຣແກຣມອື່ນໃຊ້ port 8080 ຢູ່ ໃຫ້ກວດວ່າແມ່ນໃຜ:

```powershell
docker ps
```

ຖ້າເປັນ container ອື່ນຂອງທ່ານເອງ ໃຫ້ຢຸດມັນ:

```powershell
docker stop <ຊື່ container>
```

### `pull access denied` ຫຼື `image not found` ຕອນ up

ທ່ານຍັງບໍ່ໄດ້ load image ຂອງຖານຂໍ້ມູນ ກັບໄປເຮັດຂັ້ນຕອນທີ 4 ກ່ອນ ແລ້ວກວດດ້ວຍ:

```powershell
docker image ls cy4it-db
```

ຕ້ອງເຫັນແຖວ `cy4it-db  1.1` ຖ້າຍັງບໍ່ເຫັນ ແປວ່າ `docker load` ຍັງບໍ່ສຳເລັດ

### `metrobank-web` ຂຶ້ນເປັນ `Exited`

ອ່ານ log ເບິ່ງກ່ອນ:

```powershell
docker compose logs web
```

- ຖ້າເຫັນ `waiting for database...` ວົນຢູ່ → ລໍຖ້າອີກ 30 ວິນາທີ ຖານຂໍ້ມູນຍັງບໍ່ພ້ອມ
- ຖ້າເຫັນ `name resolution` ຫຼື network error → **ຢ່າກົດປຸ່ມ ▶ ໃນ Docker Desktop**
  ໃຫ້ແລ່ນຄຳສັ່ງນີ້ແທນ:

```powershell
docker compose up -d --force-recreate web
```

> **ກົດລະບຽບຂໍ້ດຽວທີ່ກັນບັນຫາໄດ້ 90%:**
> ເປີດລະບົບດ້ວຍ `docker compose up -d` ເທົ່ານັ້ນ **ຫ້າມກົດປຸ່ມ ▶ ໃນ Docker Desktop**
>
> *Always start with `docker compose up -d`. Never use the ▶ button.*

### ໜ້າເວັບເປີດໄດ້ແຕ່ທຸກໜ້າຂຶ້ນ error

ຖານຂໍ້ມູນລົ້ມ — ຣີສະຕາດມັນ:

```powershell
docker compose restart db
```

### ຍັງແກ້ບໍ່ໄດ້

ລ້າງແລ້ວເລີ່ມໃໝ່ທັງໝົດ:

```powershell
docker compose down -v
docker compose up -d --build
```

ຖ້າຍັງບໍ່ໄດ້ ໃຫ້ຖ່າຍຮູບໜ້າຈໍຂອງ `docker compose ps` ແລະ `docker compose logs web`
ແລ້ວສົ່ງໃຫ້ຜູ້ສອນ

---

## 9 · ຈົບຄາບຮຽນແລ້ວ / After class

```powershell
docker compose down
```

ຖ້າຢາກລຶບອອກຈາກເຄື່ອງທັງໝົດ:

```powershell
docker compose down -v
docker image rm cy4it-student-web cy4it-db:1.1
```

---

## 10 · ຂໍ້ຕົກລົງ / Ground rules

1. ແລ່ນຢູ່ໃນເຄື່ອງຂອງທ່ານເອງເທົ່ານັ້ນ — ບໍ່ເອົາຂຶ້ນ server ຫຼື internet
2. ຂໍ້ມູນລູກຄ້າທັງໝົດໃນລະບົບເປັນ**ຂໍ້ມູນສົມມຸດ** ບໍ່ແມ່ນຂອງຄົນຈິງ
3. ເຕັກນິກທີ່ຮຽນນີ້ໃຊ້ໄດ້ກັບລະບົບທີ່ທ່ານເປັນເຈົ້າຂອງ ຫຼື ໄດ້ຮັບອະນຸຍາດເປັນລາຍລັກອັກສອນເທົ່ານັ້ນ
4. ການທົດສອບລະບົບຂອງຄົນອື່ນໂດຍບໍ່ໄດ້ຮັບອະນຸຍາດ **ຜິດກົດໝາຍ**

ເອກະສານໃບງານຢູ່ທີ່ [WORKSHEET.md](WORKSHEET.md)
