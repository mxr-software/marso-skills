# Get the API key

The add-on needs a Marso API key for the library, generation and imports. Installing needs none. The user creates the key and pastes it into Blender; the agent never sees it.

## The steps to give the user

1. Click the link button beside **API Key** in Blender's Marso preferences, or open `https://marso.app/dashboard/projects?settings=api` in your browser. If you have no account, choose **Sign up** on the sign-in page and create one; otherwise sign in. You land on the API keys settings.
2. Create a new key, give it a name you will recognise (such as the computer's name) and copy it. The full key is shown only once.
3. In Blender, the Preferences window is open at **Marso** (otherwise **Edit → Preferences → Add-ons**, search **Marso**). Paste the key into **API Key**. The field hides it.
4. Click the ☰ menu at the bottom left of Preferences and choose **Save Preferences**.
5. Open **Advanced** in the Marso preferences and click **Connect** under **Agent Connection**. (It also connects by itself the next time Blender starts.)
6. Come back here and say **next**.

Send the steps as one message, then wait for the user.

## When the user says next

- Run `verify`. `valid` means Marso accepted the key.
- `no_key`: the key is not in the saved preferences. Ask the user to check the field and use **Save Preferences** again.
- `refused`: Marso rejected the key. Ask the user to copy it again from the API keys settings, or create a new one, paste it and save. Ask once more at most; after a second `refused`, report it.
- `offline`: Online Access is off; run `apply` again with Blender closed.
- `unreachable`: Marso did not answer. Report the step as unverified and suggest trying again later.
- `incompatible`: the installed add-on does not have the internals the check reads. Report the key as unverified and check it through the Blender MCP with `get_configuration` and a library refresh instead.

With nobody to answer any of these, report the `api_key` status and stop.

## A key pasted into the chat

Do not store, repeat or log it. Ask the user to paste it into Blender instead. If the chat is saved or shared, suggest they delete that key on the API keys page and create a new one.
