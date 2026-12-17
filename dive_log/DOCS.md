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

## Connect directly to PADI
On the main Dive Log screen, enter your PADI email and password and select **Connect to PADI**. These credentials are used by the local PADI-MCP process. Disconnecting or restarting the app ends the session. Use **Import all PADI dives** to store metric dive records on Home Assistant. Repeated imports update matching PADI IDs. Open **Saved PADI dives** to check the details. Attached images are separate from the JSON export.

To log a selected recreational Subsurface dive, enable **Allow adding a selected dive** when connecting. Open your Subsurface XML export and review the comparison. Select **Add to PADI**, confirm the title and dive type, then select **Save this dive to PADI**. The app sends the date, site, start time, depth and duration. If confirmation is lost, import again and check your PADI logbook. Previous submissions are recorded locally to prevent accidental repeats. Social-only sign-ins and extra verification may require attention on the PADI website.

The app bundles the unofficial [PADI-MCP](https://github.com/Mrc527/PADI-MCP) project under the MIT license. It communicates with PADI using a local process.
