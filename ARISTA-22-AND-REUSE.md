# A firmware update that sends reusable Wi-Fi access points back to e-waste

Arista sells its Wi-Fi access points (the former Mojo Networks and AirTight
line) managed from Arista's cloud. When a unit is retired or its licence
lapses, it does nothing useful, and it usually goes to e-waste. Schools bought
a lot of them.

This year I ported current OpenWrt to nine of these models, from a Wi-Fi 5 wall
plate to a Wi-Fi 7 ceiling AP with two 10G ports. One command on a PC installs
it over the network. The installer saves the AP's own firmware first and can
put it back. With OpenWrt a retired unit is an ordinary standalone access point
that gets current security fixes. Six of them serve my house and lab every day.

## What changed

Arista's firmware 22 changes that in two ways.

1. It closes the way in my installer used over the network. That is Arista's
   software to change, and I have no complaint about it.
2. On access points with secure boot, the upgrade to 22 also installs a new
   boot loader that starts only software Arista signed. Nothing else starts,
   not even through the console port. The owner gets no key and no switch.

The second change is the one that matters. I have seen it on the one AP on
Arista 22 that I have been able to examine.

## What it means for reuse

- **An AP that was upgraded to 22** can still be converted, but only after it
  is downgraded to Arista 20 or older with Arista's own upgrade, which puts the
  old boot loader back. One user has done this. It needs Arista's older
  firmware file, which only Arista supplies.
- **An AP, model or hardware revision that has only ever had 22** has no older
  boot loader to go back to. I have not had such a unit to test, but as far as
  I can tell it has no path to other software at all. When its first owner
  retires it, it is scrap.
- **The downgrade is open only as long as Arista leaves it open.** A later
  release can close it.

So the nine models I ported stay reusable only while they stay on older
firmware, and the models that come next may never be reusable.

## Why this is an e-waste problem

The world produced 62 million tonnes of e-waste in 2022, and less than a
quarter of it was documented as properly collected and recycled (UN Global
E-waste Monitor 2024). An access point has no moving parts and nothing that
wears out quickly. These units can serve for ten years or more. What ends their
life is software: a licence, a cloud account, and now a boot loader lock.

## What would fix it

Secure boot is not the problem. It protects an AP while it is in service. The
problem is that only the vendor holds the key, for good. PCs solved this long
ago: the owner can turn Secure Boot off or load their own key.

- Vendors should give the owner an unlock, at the latest when support ends or
  the licence lapses, and it should pass to second-hand owners.
- Buyers with scale, such as school districts, cities and agencies, can put
  "unlock at end of support" in their purchasing terms.
- Right-to-repair laws should cover business equipment and the software locks
  on it, not only consumer goods and spare parts.

Arista's own firmware for these APs starts from OpenWrt. It is built with
Qualcomm's SDK, which is based on OpenWrt: the stock kernel's boot line names
"OpenWrt GCC" as its compiler, and firmware 22 still runs OpenWrt's init system
and message bus (procd and ubus). So the software Arista ships began as the
same open project its boot loader now locks out.

I am not asking Arista to support OpenWrt or to weaken anything on a network it
manages. I am asking that hardware people bought, and then bought again
second-hand, can go on working after the vendor is done with it.

What to do with an AP today is in
[install/README.md](install/README.md#arista-firmware-22-and-later): check the
Arista version before you buy one for OpenWrt, and install OpenWrt before
upgrading one to 22.

A personal project, not affiliated with Arista.
