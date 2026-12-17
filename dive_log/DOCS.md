# Dive Log
## Save a dive from the PADI website
1. Select **Open PADI logbook → Open PADI website**. The first Home Assistant user who opens the browser owns this private archive. Use the same HA account on your other devices.
2. Sign in to PADI in the embedded browser and open a dive. Use **Scroll down** or **Scroll up** below the browser to move through the list. On a phone, expand the side toolbar to open the keyboard.
3. Select **Read this dive**. The app reads the text displayed on the current PADI page. To capture a smaller section, highlight it in the PADI browser first.
4. Review the text, give the dive a name and select **Save to Home Assistant**. Expand the entry under **Saved dives** to check it. Identical text is saved once.
5. Select **Close PADI session** to clear the temporary browser session. Saved dives remain in the app’s private data directory after closing, restarting and updating. Include Dive Log in your Home Assistant backups.

The archive stores reviewed text. It does not import photos or generate Subsurface records automatically. PADI sign-in, device verification and access to your existing dives depend on your account. If the screen disconnects, select **Open PADI website** to reconnect. Use an HTTPS connection to Home Assistant for the embedded browser.

## Compare logbooks
Open an uncompressed Subsurface XML or SSRF export. Use the manual PADI list to enter dives or paste tab-separated rows with the date (YYYY-MM-DD), start time (HH:MM), site, duration in minutes and maximum depth in metres. Use local time for both logs. Review potential matches before exporting selected dives as XML for import into Subsurface. Use **Save PADI list** before closing the comparison page.
