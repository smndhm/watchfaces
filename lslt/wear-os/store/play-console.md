# Play Console

What the Play Console asks for LSLT, ready to paste: the steps of the first release, the answers to its forms, the release notes and the message to the testers. The listing's texts and images are in [`listing.md`](listing.md).

## Steps

1. **Create the app**: name LSLT, default language English (United States), app (not game), free. Accept the declarations. The package name is `io.github.smndhm.lslt`, the bundle's `applicationId`: it cannot change afterwards.
2. **Add the Wear OS form factor** ("Advanced settings", "Form factors", "Add form factor"): Wear OS releases go through their own tracks, apart from the phone's, which refuse a Wear OS bundle. Its steps: the Wear OS screenshots, a bundle in a Wear OS test track, then opting in to Wear OS and its review rules.
3. **Set up the app** (Dashboard, "Set up your app"): the forms below, then the listing of [`listing.md`](listing.md), English first, then its French translation ("Manage translations"), with the French feature graphic. The Wear OS screenshots go in the listing's "Wear OS" section, and stand for the two phone screenshots it asks for.
4. **Internal testing**, on the Wear OS track ("Wear OS only"): upload the bundle, the `lslt-wear-os-bundle` artifact of the `Wear OS` workflow, signed with the upload key; let Google Play sign the app (Play App Signing); add yourself as a tester. No review: open the opt-in link, then install from https://play.google.com/store/apps/details?id=io.github.smndhm.lslt on a computer, choosing the watch, as the phone's store finds it incompatible.
5. **Closed testing**, on the Wear OS track too: the same bundle, from the library, and the testers (a Google Group is simplest: [Testers](#testers)).
6. **Wait 14 days with at least 12 testers** opted in, then apply for production from the Dashboard.

## Forms

**Privacy policy**: https://smndhm.github.io/watchfaces/lslt/privacy/

**App access**: all functionality is available without special access.

**Ads**: no, the app contains no ads.

**Content rating** (IARC questionnaire): category "All other app types"; answer no to every question (violence, sexuality, language, controlled substances, gambling, user interaction, sharing of location or personal information, purchases). Expected rating: Everyone / PEGI 3.

**Target audience**: 13 and over (13–15, 16–17, 18 and over). It does not keep anyone from installing it, which the content rating decides: a watch face is not made for children, and choosing under 13 would bring the Families policy, its requirements and its stricter review.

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
Up to four optional complications around the time, such as the date and your steps: pick them in the watch face editor. Without them, LSLT looks as before.
</en-US>
<fr-FR>
Jusqu'à quatre complications facultatives autour de l'heure, comme la date et vos pas : choisissez-les dans l'éditeur de cadran. Sans elles, LSLT reste comme avant.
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
