<html class="no-js" lang="ja">
  <head>
    <meta charset="utf-8"><title>{{ channel.name }}</title>
    <style type="text/css">
    <!--
      .c-message_attachment__border {
        background-color: #e8e8e8;
        border-radius: 8px;
        flex-shrink: 0;
        width: 4px;
      }
      .c-message_attachment__body {
        width: 50%;
      }
    -->
    </style>
  </head>
  <body>

    {% macro render_message(message) -%}
      {% if message.client_msg_id is defined %}
        <li id="{{ message.client_msg_id }}"><img src="{{ members[message.user].profile.image_24 }}">{{ members[message.user].name }}:(<a href="#{{ message.client_msg_id }}">{{ message.ts | unixtime2datetime }}</a>)<pre>{{ message.text | user_id2user_name | add_url_link}}</pre></li>
      {% else %}
        {% if message.user in members %}
          <li><img src="{{ members[message.user].profile.image_24 }}">{{ members[message.user].name }}:({{ message.ts | unixtime2datetime }})<pre>{{ message.text | user_id2user_name | add_url_link}}</pre></li>
        {% else %}
          <li>UNKNOWN USER(id: {{ message.user }}):({{ message.ts | unixtime2datetime }})<pre>{{ message.text | user_id2user_name | add_url_link}}</pre></li>
        {% endif %}
      {% endif %}
    {%- endmacro %}

    {% macro render_attachments(message) -%}
      {% for attachment in message.attachments %}
        <li>
          <div class="c-message_attachment__border" style="background-color: #{{ attachment.color }}">
            <div style="margin-left: 6px;">
              {% if message.bot_id in bots %}
                <img src="{{bots[message.bot_id]["icons"]["image_36"]}}">
                <nobr>
                {{ bots[message.bot_id]["name"] }}: 
                {% if attachment.ts is defined %}
                  ({{ attachment.ts | unixtime2datetime }})
                {% else %}
                  ({{ message.ts | unixtime2datetime }})
                {% endif %}
                </nobr>
              {% endif %}

              {% if attachment.text is defined %}
                {% if attachment.title is defined %}
                  <pre>{{ attachment.title | add_url_link}}: {{ attachment.text | add_url_link}}</pre>
                {% else %}
                  <pre>{{ attachment.text | add_url_link}}</pre>
                {% endif %}
              {% elif attachment.fallback is defined %}
                  <pre>{{ attachment.fallback | add_url_link}}</pre>
              {% endif %}

              {% if attachment.image_url is defined %}
                <a href="{{ attachment.image_url }}" target="_blank"><img src="{{ attachment.image_url }}" width="{{ attachment.image_width / 2 }}" height="{{ attachment.image_height / 2 }}"></a>
              {% endif %}
            </div>
          </div>
        </li>
      {% endfor %}
    {%- endmacro %}
    {% macro render_reactions(message) -%}
      <p>(reactions: 
      {% for reaction in message.reactions %}
        {{ reaction.name }}
        {% for user in reaction.users %}
          <img src="{{ members[user].profile.image_24 }}" title="{{ members[user].name }}">
        {% endfor %}
      {% endfor %}
      )</p>
    {%- endmacro %}

    <p><a href="{{ channel.name }}.json">Download JSON</a>
    <!--
    <p><a href="../../channels.old">2020年11月以前のバックアップにアクセス</a>
    -->
    <h1>{{ channel.name }}</h1>
    <h2>{{ channel.purpose.value }}</h2>
    <ul style="background-color: white;">
      {% for ts in messages | sort(reverse = True) %}
        {% set message = messages[ts] %}
        {### members messages ###}
        {% if message.user is defined %}
          {{ render_message(message) }}

          {% if message.attachments is defined %}
            {{ render_attachments(message) }}
          {% endif %}

          {### print reactions ###}
          {% if message.reactions is defined %}
            {{ render_reactions(message) }}
          {% endif %}

          {### print replies ###}
          {% if message.replies is defined %}
              <ol style="background-color: #CCFF99;">
                {% for reply in message.replies.messages %}
                  {# print reply #}
                  {{ render_message(reply) }}
          
                  {% if reply.attachments is defined %}
                    {{ render_attachments(reply) }}
                  {% endif %}

                  {# print reply reactions #}
                  {% if reply.reactions is defined %}
                    {{ render_reactions(reply) }}
                  {% endif %}
                {% endfor %}
              </ol>
          {% endif %}
        {% endif %}

        {### bot messages ###}
        {% if message.subtype is defined and message.subtype == "bot_message" %}
          {% if message.text != "" %}
            <li>
              <div style="margin-left: 6px;">
                {% if message.bot_id in bots %}
                  <img src="{{bots[message.bot_id]["icons"]["image_36"]}}">
                  {{bots[message.bot_id]["name"]}}
                {% endif %}
                ({{ message.ts | unixtime2datetime }})
                <pre>{{ message.username }}: {{ message.text | add_url_link}}</pre>
              </div>
            </li>
          {% endif %}
          {% if message.attachments is defined %}
            {{ render_attachments(message) }}
          {% endif %}

          {% if message.reactions is defined %}
            {{ render_reactions(message) }}
          {% endif %}
        {% endif %}
      {% endfor %}
    </ul>
  </body>
</html>
