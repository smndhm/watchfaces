# Play Console

What the Play Console asks for LSLT, ready to paste: the steps of the first release, the answers to its forms, the release notes and the message to the testers. The listing's texts and images are in [`listing.md`](listing.md).

## Steps

1. **Create the app**: name LSLT, default language English (United States), app (not game), free. Accept the declarations.
2. **Set up the app** (Dashboard, "Set up your app"): the forms below, then the listing of [`listing.md`](listing.md), with its French translation. The form factor is Wear OS: add it under "Advanced settings", "Form factors", with the Wear OS screenshots.
3. **Closed testing**: create a track, add the testers (a Google Group is simplest: [Testers](#testers)), and upload the bundle: the `lslt-wear-os-bundle` artifact of the `Wear OS` workflow, signed with the upload key. Let Google Play sign the app (Play App Signing).
4. **Wait 14 days with at least 12 testers** opted in, then apply for production from the Dashboard.

## Forms

**Privacy policy**: https://smndhm.github.io/watchfaces/lslt/privacy/

**App access**: all functionality is available without special access.

**Ads**: no, the app contains no ads.

**Content rating** (IARC questionnaire): category "All other app types"; answer no to every question (violence, sexuality, language, controlled substances, gambling, user interaction, sharing of location or personal information, purchases). Expected rating: Everyone / PEGI 3.

**Target audience**: 13 and over. A watch face is not made for children: choosing under 13 would bring the Families policy, which does not apply here.

**News app**: no. **Health apps**: no. **Financial features**: no. **Government app**: no. **COVID-19**: not a contact tracing or status app.

**Data safety**:

- Does your app collect or share any of the required user data types? **No.**
- Is all of the user data collected by your app encrypted in transit? Not applicable: no data.
- Do you provide a way for users to request that their data is deleted? Not applicable: no data.

LSLT has no code (Watch Face Format), no permission and no network access: the chosen preset stays on the watch.

## Release notes

Release notes are at most 500 characters per language.

```
<en-US>
First release: LSLT, the minimalist watch face whose digits grow bolder as time goes by, in 18 color presets, black and white and Christmas included, with thin digits on black in always-on mode.
</en-US>
<fr-FR>
Première version : LSLT, le cadran minimaliste dont les chiffres s'épaississent avec le temps, en 18 préréglages de couleurs, dont noir et blanc et Noël, avec des chiffres fins sur fond noir en mode toujours allumé.
</fr-FR>
```

### 1.1.0

```
<en-US>
Two optional complications, above and below the time, such as the date and your steps: pick them in the watch face editor. Without them, LSLT looks as before.
</en-US>
<fr-FR>
Deux complications facultatives, au-dessus et au-dessous de l'heure, comme la date et vos pas : choisissez-les dans l'éditeur de cadran. Sans elles, LSLT reste comme avant.
</fr-FR>
```

## Testers

A Google Group for the testers: each joins it, and the closed test lists the group's address rather than each person's.

1. Create a group on https://groups.google.com, for example `lslt-testers`, which anyone can ask to join, or where you add the members.
2. In the closed test, "Testers", add the group's address.
3. Send the testers the opt-in link the Play Console gives, with the message below.

They need a Google account; a Wear OS watch to try it, which the 12 do not all need: what counts is that they stay opted in for 14 days.

**Message**

> Salut ! Je publie sur Google Play un cadran pour montre Wear OS, LSLT : quatre chiffres qui s'épaississent au fil des minutes. Google demande qu'au moins 12 personnes le testent pendant 14 jours avant la sortie : est-ce que tu veux bien en faire partie ?
>
> 1. Rejoins le groupe : <adresse du groupe>
> 2. Ouvre ce lien et accepte de devenir testeur : <lien d'inscription au test>
> 3. Si tu as une montre Wear OS, installe LSLT depuis Google Play et choisis-le dans tes cadrans.
>
> Reste inscrit au moins 14 jours, c'est tout ce qu'il faut. Merci !
