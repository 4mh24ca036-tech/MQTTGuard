/**
 * Plain-language grouping of the 33 model features for the guided form.
 *
 * The model needs every feature, so all 33 appear here, split into four
 * sections that follow one MQTT exchange: the TCP segment, the connection
 * handshake, the message itself, and the subscription/Last-Will fields.
 * Labels describe what the field records; they never suggest a value.
 */

export type GuidedField = {
  name: string;
  label: string;
  hint: string;
  /** The few fields that carry the eligibility evidence we can explain. */
  key?: boolean;
};

export type GuidedSection = {
  id: string;
  title: string;
  description: string;
  fields: GuidedField[];
};

export const guidedSections: GuidedSection[] = [
  {
    id: "tcp",
    title: "1 · TCP segment",
    description:
      "What the capture recorded about the TCP segment that carried the packet. tcp.len decides whether the segment can hold an MQTT message at all.",
    fields: [
      {
        name: "tcp.flags",
        label: "TCP flags",
        hint: "Hex flag word as written by the capture tool, e.g. 0x00000018 for PSH+ACK.",
        key: true,
      },
      {
        name: "tcp.time_delta",
        label: "Time since previous packet (s)",
        hint: "Seconds between this segment and the one before it.",
      },
      {
        name: "tcp.len",
        label: "TCP payload length (bytes)",
        hint: "0 means the segment carries no data, so no MQTT message can be inside it.",
        key: true,
      },
    ],
  },
  {
    id: "connection",
    title: "2 · MQTT connection",
    description:
      "Fields from the CONNECT / CONNACK handshake. A client that connects over and over is the pattern behind bruteforce and flooding traffic.",
    fields: [
      { name: "mqtt.protoname", label: "Protocol name", hint: "Saved category, usually MQTT." },
      { name: "mqtt.proto_len", label: "Protocol name length", hint: "Bytes used by the protocol name." },
      { name: "mqtt.ver", label: "Protocol version", hint: "4 for MQTT 3.1.1, 3 for MQTT 3.1." },
      {
        name: "mqtt.kalive",
        label: "Keep-alive (s)",
        hint: "Interval the client promises to send traffic at.",
        key: true,
      },
      {
        name: "mqtt.conflags",
        label: "Connect flags (hex)",
        hint: "Combined connect flag word, e.g. 0x00000002.",
      },
      { name: "mqtt.conflag.cleansess", label: "Clean session", hint: "1 when the client asked for a clean session." },
      { name: "mqtt.conflag.willflag", label: "Will flag", hint: "1 when a Last Will message was registered." },
      { name: "mqtt.conflag.passwd", label: "Password flag", hint: "1 when a password was supplied." },
      { name: "mqtt.conflag.uname", label: "Username flag", hint: "1 when a username was supplied." },
      { name: "mqtt.conflag.qos", label: "Will QoS", hint: "Quality of service level requested for the Last Will." },
      { name: "mqtt.conflag.retain", label: "Will retain", hint: "1 when the Last Will should be retained." },
      { name: "mqtt.conflag.reserved", label: "Reserved flag", hint: "Protocol-defined reserved bit; 0 in valid traffic." },
      { name: "mqtt.conack.flags", label: "Connack flags (hex)", hint: "Acknowledgement flag word." },
      { name: "mqtt.conack.flags.reserved", label: "Connack reserved", hint: "Reserved acknowledgement bit; 0 in valid traffic." },
      { name: "mqtt.conack.flags.sp", label: "Connack session present", hint: "1 when the broker resumed a stored session." },
      { name: "mqtt.conack.val", label: "Connack return code", hint: "0 accepted, 5 not authorised." },
    ],
  },
  {
    id: "packet",
    title: "3 · MQTT message",
    description:
      "Fields of the MQTT control packet itself. The message type is the clearest evidence that tshark decoded MQTT for this row.",
    fields: [
      {
        name: "mqtt.msgtype",
        label: "Message type",
        hint: "1 CONNECT, 3 PUBLISH, 4 PUBACK, 8 SUBSCRIBE, 12 PINGREQ …",
        key: true,
      },
      { name: "mqtt.len", label: "Remaining length", hint: "Bytes after the fixed header." },
      { name: "mqtt.hdrflags", label: "Header flags (hex)", hint: "QoS, retain and duplicate bits of the fixed header." },
      { name: "mqtt.msgid", label: "Message identifier", hint: "Packet identifier for QoS 1/2 messages." },
      { name: "mqtt.qos", label: "QoS", hint: "Delivery guarantee requested for this message." },
      { name: "mqtt.retain", label: "Retain", hint: "1 when the broker should keep the message." },
      { name: "mqtt.dupflag", label: "Duplicate", hint: "1 when the message is a retransmission." },
      {
        name: "mqtt.msg",
        label: "Message payload",
        hint: "Topic and payload as recorded by the capture tool (hex or text).",
        key: true,
      },
    ],
  },
  {
    id: "will",
    title: "4 · Subscription and Last Will",
    description:
      "Fields that only appear for SUBSCRIBE and for a registered Last Will. They are blank for most rows.",
    fields: [
      { name: "mqtt.sub.qos", label: "Subscribe QoS", hint: "Requested QoS of a SUBSCRIBE." },
      { name: "mqtt.suback.qos", label: "Suback QoS", hint: "Granted QoS returned by the broker." },
      { name: "mqtt.willtopic", label: "Will topic", hint: "Topic of the Last Will message." },
      { name: "mqtt.willtopic_len", label: "Will topic length", hint: "Bytes used by the will topic." },
      { name: "mqtt.willmsg", label: "Will message", hint: "Body of the Last Will message." },
      { name: "mqtt.willmsg_len", label: "Will message length", hint: "Bytes used by the Last Will body." },
    ],
  },
];

export const guidedFieldNames: string[] = guidedSections.flatMap((section) =>
  section.fields.map((field) => field.name),
);
