# coding: utf-8

import json
import pathlib
import shutil
import datetime
import re
from jinja2 import Environment, FileSystemLoader, pass_context

@pass_context
def unixtime2datetime(context, value):
    return str(datetime.datetime.fromtimestamp(float(value)))

@pass_context
def user_id2user_name(context, message):
    for member_id in context.parent["members"]:
        message = message.replace("<@" + member_id + ">", "@" + context.parent["members"][member_id]["name"])
    return message

@pass_context
def add_url_link(context, message):
    return re.sub(r"(https?://[\w/:%#\$&\?\(\)~\.=\+\-]+)", r'<a href="\1">\1</a>', message)

class SlackJsonToHtml:
    def __init__(self):
        self.config = self.__get_config()

        #env = Environment(loader = FileSystemLoader('./templates'), autoescape = True)
        env = Environment(loader = FileSystemLoader('./templates'))
        env.filters['unixtime2datetime'] = unixtime2datetime
        env.filters['user_id2user_name'] = user_id2user_name
        env.filters['add_url_link'] = add_url_link
        self.template = env.get_template('history.tpl')

        self.members = self.__load_json_file(self.config["BackupDirectory"] + "/members.json")
        self.bots = self.__load_json_file(self.config["BackupDirectory"] + "/bots.json")

        self.__create_html_file()

    def __create_html_file(self):
        # make HTML output directory if directory is not exists.
        pathlib.Path(self.config["HTMLOutputDirectory"]).mkdir(exist_ok=True)

        backup_history_directory = pathlib.Path(self.config["BackupHistoryDirectory"])
        for json_filepath in backup_history_directory.glob("**/*.json"):
            # copy json to web publish directory 
            shutil.copy(json_filepath, self.config["HTMLOutputDirectory"])

            channel_name = json_filepath.stem
            with open(str(json_filepath), "rb") as json_file:
                render_data = json.load(json_file)
                render_data["members"] = self.members
                render_data["bots"] = self.bots
                with open(self.config["HTMLOutputDirectory"] + "/" + json_filepath.name + ".html", 'w') as html_file:
                    html_file.write(self.template.render(render_data))

    def __get_config(self):
        json_filepath = pathlib.Path("./config.json")
        if(not json_filepath.exists()):
            return {}
        with open(str(json_filepath), "rb") as json_file:
            return json.load(json_file)

    def __load_json_file(self, filepath):
        json_filepath = pathlib.Path(filepath)
        if(not json_filepath.exists()):
            return {}
        with open(str(json_filepath), "rb") as json_file:
            return json.load(json_file)

SlackJsonToHtml()
