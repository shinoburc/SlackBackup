# coding: utf-8

import requests
import json
import pathlib
import time

class SlackAPI:
    def __init__(self, token):
        self.token = token

        self.BASE_URI    = "https://slack.com/api"
        self.CONVERSATIONS_LIST_URI    = self.BASE_URI + "/conversations.list"
        self.CONVERSATIONS_HISTORY_URI = self.BASE_URI + "/conversations.history"
        self.CONVERSATIONS_REPLIES_URI = self.BASE_URI + "/conversations.replies"
        self.CONVERSATIONS_MEMBERS_URI = self.BASE_URI + "/conversations.members"
        self.USERS_LIST_URI            = self.BASE_URI + "/users.list"
        self.BOTS_INFO_URI             = self.BASE_URI + "/bots.info"
        self.USERS_CONVERSATIONS_URI   = self.BASE_URI + "/users.conversations"

    def conversations_list(self):
        response = requests.get(self.CONVERSATIONS_LIST_URI + "?token=" + self.token)
        response.raise_for_status()
        return response.json()

    def new_conversations_list(self):
        all_channels = []
        cursor = None
        has_more = True
        retry_count = 0
        max_retries = 5

        while has_more:
            #url = self.CONVERSATIONS_LIST_URI + "?token=" + self.token + "&exclude_archived=true" + "&limit=100"
            url = self.CONVERSATIONS_LIST_URI + "?token=" + self.token + "&exclude_archived=true"
            if cursor:
                url += "&cursor=" + cursor

            try:
                response = requests.get(url)
                response.raise_for_status()
                retry_count = 0  # Reset retry count on success
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 429:
                    retry_count += 1
                    if retry_count > max_retries:
                        raise e
                    # Get retry-after header if available, otherwise use exponential backoff
                    retry_after = int(e.response.headers.get('Retry-After', 2 ** retry_count))
                    print(f"Rate limited. Waiting {retry_after} seconds before retry {retry_count}/{max_retries}...")
                    time.sleep(retry_after)
                    continue
                else:
                    raise e

            data = response.json()

            if "channels" in data:
                all_channels.extend(data["channels"])

            has_more = data.get("response_metadata", {}).get("next_cursor", None) is not None
            if has_more:
                cursor = data["response_metadata"]["next_cursor"]
                # Add a small delay between requests to avoid rate limiting
                time.sleep(1)

        return {"channels": all_channels}

    def conversations_history(self, channel):
        response = requests.get(self.CONVERSATIONS_HISTORY_URI + "?token=" + self.token + "&channel=" + channel["id"] + "&limit=10000")
        response.raise_for_status()
        history = response.json()

        while response.json()["has_more"]:
            cursor = response.json()["response_metadata"]["next_cursor"]
            response = requests.get(self.CONVERSATIONS_HISTORY_URI + "?token=" + self.token + "&channel=" + channel["id"] + "&limit=10000" + "&cursor=" + cursor)
            history["messages"].extend(response.json()["messages"])
        return history

    def conversations_replies(self, channel, ts):
        response = requests.get(self.CONVERSATIONS_REPLIES_URI + "?token=" + self.token + "&channel=" + channel["id"] + "&ts=" + ts)
        response.raise_for_status()
        replies = response.json()

        while response.json()["has_more"]:
            cursor = response.json()["response_metadata"]["next_cursor"]
            response = requests.get(self.CONVERSATIONS_REPLIES_URI + "?token=" + self.token + "&channel=" + channel["id"] + "&ts=" + ts + "&cursor=" + cursor)
            replies["messages"].extend(response.json()["messages"])
        return replies

    def conversations_members(self, channel):
        response = requests.get(self.CONVERSATIONS_MEMBERS_URI + "?token=" + self.token + "&channel=" + channel["id"])
        response.raise_for_status()
        return response.json()

    def users_list(self):
        response = requests.get(self.USERS_LIST_URI + "?token=" + self.token)
        response.raise_for_status()
        return response.json()

    def bots_info(self, bot_id):
        response = requests.get(self.BOTS_INFO_URI + "?token=" + self.token + "&bot=" + bot_id)
        response.raise_for_status()
        return response.json()

    def users_conversations(self):
        response = requests.get(self.USERS_CONVERSATIONS_URI + "?token=" + self.token)
        response.raise_for_status()
        return response.json()

class SlackBackup:
    def __init__(self):
        self.config = self.__get_config()

        self.api = SlackAPI(self.config["OAuthAccessToken"])
        self.backup_directory = self.config["BackupDirectory"]
        self.backup_history_directory = self.config["BackupHistoryDirectory"]

        # make backup_directory if directory is not exists.
        pathlib.Path(self.backup_directory).mkdir(exist_ok=True)
        pathlib.Path(self.backup_history_directory).mkdir(exist_ok=True)

        #### members
        self.members = self.__get_members()

        #### bots
        self.bots = {}

        # dump members into members.json
        with open(self.backup_directory + "/members.json", 'w') as members_json_file:
            json.dump(self.members, members_json_file, indent=4)

        #### channels
        self.channels = self.__get_channels()
        with open(self.backup_directory + "/channels.json", 'w') as channels_json_file:
            json.dump(self.channels, channels_json_file, indent=4)

        #### backup_history
        self.backup()
        # TODO: get latest channels history from slack API
        # TODO: load channels history json file from {channel}.history.json
        # TODO: merge channels hisotry and latest channels history
        # TODO: save {channel}.history.json

        # TODO: generate html from channels history json file

    def backup(self):
        for channel in self.channels:
            self.backup_history(channel)

    def backup_history(self, channel):
        history = self.api.conversations_history(channel)

        history = self.__add_timestamp_index(history)

        for ts in history:
            # contain thread messages
            if "thread_ts" in  history[ts]:
                history[ts]["replies"] = self.api.conversations_replies(channel, history[ts]["thread_ts"])
            # get bot info and store self.bots
            if "bot_id" in  history[ts]:
                if history[ts]["bot_id"] not in self.bots:
                    bot_info = self.api.bots_info(history[ts]["bot_id"])
                    if bot_info["ok"]:
                        self.bots[bot_info["bot"]["id"]] = bot_info["bot"]
        latest_history_json = { "channel": channel, "messages": history }
        self.__save_bots()

        history_json_filepath = self.backup_history_directory + "/" + channel["name"] + ".json"
        history_json = self.__load_json_file(history_json_filepath)

        # merge history_json and latest_history_json
        if "messages" in history_json:
            history_json["messages"].update(latest_history_json["messages"])
            history_json["channel"] = latest_history_json["channel"]
        else:
            history_json = latest_history_json

        with open(history_json_filepath, 'w') as history_json_file:
            json.dump(history_json, history_json_file, indent=4)

    def __get_config(self):
        json_filepath = pathlib.Path("./config.json")
        if(not json_filepath.exists()):
            return {}
        with open(str(json_filepath), "rb") as json_file:
            return json.load(json_file)

    def __get_members(self):
        # load current members from members.json
        members = self.__load_json_file(self.backup_directory + "/members.json")

        # get latest members from slack API
        users_list = self.api.users_list()
        latest_members = {}
        for member in users_list["members"]:
            latest_members[member["id"]] = member

        # merge members and latest_members
        members.update(latest_members)
        return members

    def __save_bots(self):
        # load current bots from bots.json
        bots = self.__load_json_file(self.backup_directory + "/bots.json")

        # merge members and latest_members
        bots.update(self.bots)

        with open(self.backup_directory + "/bots.json", 'w') as bots_json_file:
            json.dump(bots, bots_json_file, indent=4)

    def __load_json_file(self, filepath):
        json_filepath = pathlib.Path(filepath)
        if(not json_filepath.exists()):
            return {}
        with open(str(json_filepath), "rb") as json_file:
            return json.load(json_file)

    def __get_channels(self):
        if self.config["BackupTargetChannels"] == "UserMayAccess":
            response = self.api.users_conversations()
        else:
            response = self.api.conversations_list()
        return response["channels"]

    def __add_timestamp_index(self, history):
        timestamp_index_history = {}
        for message in history["messages"]:
            timestamp_index_history[message["ts"]] = message;
        return timestamp_index_history

'''
{ 
    "channel": "channel name",
    "messages": [
        {
            "user_id": "U1TMT8GTX",
            "text": "Hello World!",
            "ts": "1605676603.001400",
            "thread_ts": "1605676603.001400",
            "reply_count": 4,
            "reply_users_count": 1,
            "latest_reply": "1605676631.002100",
            "reply_users": [
                "U0NQ0R2CW"
            ],
            "replies": [
                {
                    "user_id": "U1TMT8GTX",
                    "text": "Hello Slack!",
                    "ts": "1605676603.001400",
                    ...
                },
                {
                    "user_id": "U1TMT8GTX",
                    "text": "Hello Slack!",
                    "ts": "1605676603.001400",
                    ...
                }
            ]
    "original": [
       ... original json
    ]
}
'''

SlackBackup()
