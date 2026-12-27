attribute \generator "Amaranth"
attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:389"
attribute \top 1
module \fls_eth_mac_prim

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:317"
  memory width 9 size 4096 \rx_mem

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:81"
  wire width 1 \pkt_w_en

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:80"
  attribute \init 12'000000000000
  wire width 12 \pk_level

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:78"
  attribute \init 11'00000000000
  wire width 11 \pk_produce

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:83"
  wire width 1 \pkt_r_en

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:79"
  attribute \init 11'00000000000
  wire width 11 \pk_consume

  attribute \src "/usr/lib/python3.12/contextlib.py:144"
  attribute \init 3'000
  wire width 3 \mac_tx_fsm_state

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:93"
  wire width 1 \r_rdy

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:220"
  wire width 1 \req_s

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:222"
  attribute \init 1'0
  wire width 1 \req_d

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:239"
  attribute \init 16'0000000000000000
  wire width 16 \frame_len

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:92"
  wire width 15 \r_data

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:226"
  attribute \init 5'00000
  wire width 5 \n_left

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:149"
  attribute \init 5'00000
  wire width 5 \cdc_n

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh0

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb0

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh1

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb1

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh2

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb2

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh3

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb3

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh4

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb4

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh5

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb5

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh6

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb6

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh7

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb7

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh8

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb8

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh9

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb9

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh10

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb10

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh11

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb11

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh12

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb12

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh13

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb13

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh14

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb14

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  attribute \init 16'0000000000000000
  wire width 16 \dsh15

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  attribute \init 16'0000000000000000
  wire width 16 \cdb15

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:232"
  attribute \init 16'0000000000000000
  wire width 16 \e_r

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:69"
  attribute \init 1'0
  wire width 1 \cdc_ack_tog

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:242"
  attribute \init 1'0
  wire width 1 \level_ok

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:241"
  attribute \init 16'0000000000000000
  wire width 16 \remaining

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:247"
  attribute \init 1'0
  wire width 1 \rd_v

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:248"
  attribute \init 1'0
  wire width 1 \rd_v2

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:249"
  attribute \init 8'00000000
  wire width 8 \rd_byte

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:101"
  wire width 18 \dob

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:250"
  attribute \init 1'0
  wire width 1 \rd_last

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:240"
  attribute \init 5'00000
  wire width 5 \ifg

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:169"
  attribute \init 1'0
  wire width 1 \space_ok_r

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:165"
  wire width 12 \level_s

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:151"
  attribute \init 1'0
  wire width 1 \commit_active

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:171"
  wire width 1 \ack_s

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:150"
  attribute \init 1'0
  wire width 1 \req_tog

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:152"
  attribute \init 1'0
  wire width 1 \pend_desc

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:161"
  attribute \init 1'0
  wire width 1 \in_v

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:146"
  attribute \init 5'00000
  wire width 5 \cnt

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:153"
  attribute \init 15'000000000000000
  wire width 15 \desc_word

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:163"
  attribute \init 1'0
  wire width 1 \in_last

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:162"
  attribute \init 8'00000000
  wire width 8 \in_byte

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:147"
  attribute \init 15'000000000000000
  wire width 15 \w_len

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:356"
  attribute \init 1'0
  wire width 1 \issued

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:354"
  attribute \init 11'00000000000
  wire width 11 \issue

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:352"
  attribute \init 11'00000000000
  wire width 11 \r_len

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:241"
  wire width 9 \rp__data

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:353"
  attribute \init 1'0
  wire width 1 \err_l

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:355"
  attribute \init 11'00000000000
  wire width 11 \out_i

  attribute \src "/usr/lib/python3.12/contextlib.py:144"
  attribute \init 1'0
  wire width 1 \mac_rx_rd_state

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:93"
  wire width 1 \r_rdy$95

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:351"
  attribute \init 12'000000000000
  wire width 12 \base

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:92"
  wire width 13 \r_data$97

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:89"
  wire width 1 \w_en

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:94"
  wire width 1 \r_en

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:87"
  wire width 15 \w_data

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:82"
  wire width 9 \pkt_w_data

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:400"
  wire width 1 \wp__en

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:328"
  attribute \init 1'0
  wire width 1 \drop

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:326"
  attribute \init 11'00000000000
  wire width 11 \w_idx

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:401"
  wire width 12 \wp__addr

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:325"
  attribute \init 1'0
  wire width 1 \w_sel

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:402"
  wire width 9 \wp__data

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:240"
  wire width 12 \rp__addr

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:239"
  wire width 1 \rp__en

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:94"
  wire width 1 \r_en$110

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:89"
  attribute \init 1'0
  wire width 1 \w_en$111

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:327"
  attribute \init 1'0
  wire width 1 \w_err

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:88"
  wire width 1 \w_rdy

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:87"
  attribute \init 13'0000000000000
  wire width 13 \w_data$114

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:50"
  wire width 8 input 0  \mac_tx_w_data

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:51"
  wire width 1 input 1  \mac_tx_w_en

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:52"
  wire width 1 input 2  \mac_tx_w_last

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:60"
  wire width 1 input 3  \mac_rx_dv_i

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:61"
  wire width 1 input 4  \mac_rx_err_i

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:62"
  wire width 8 input 5  \mac_rx_byte_i

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 6  \clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 7  \rst

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 8  \eth_rx_clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 9  \eth_rx_rst

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 10  \eth_tx_clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 11  \eth_tx_rst

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:53"
  wire width 1 output 12  \mac_tx_w_ready

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:54"
  attribute \init 1'0
  wire width 1 output 13  \mac_tx_w_ovf

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:56"
  attribute \init 1'0
  wire width 1 output 14  \mac_tx_en

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:57"
  attribute \init 1'0
  wire width 1 output 15  \mac_tx_err

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:58"
  attribute \init 8'00000000
  wire width 8 output 16  \mac_tx_byte

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:64"
  attribute \init 1'0
  wire width 1 output 17  \mac_rx_valid

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:65"
  attribute \init 8'00000000
  wire width 8 output 18  \mac_rx_byte

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:66"
  attribute \init 1'0
  wire width 1 output 19  \mac_rx_last

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:67"
  attribute \init 1'0
  wire width 1 output 20  \mac_rx_err

  wire width 1 $1

  wire width 1 $2

  wire width 12 $3

  wire width 12 $4

  wire width 1 $5

  wire width 1 $6

  wire width 1 $7

  wire width 1 $8

  wire width 1 $9

  wire width 1 $10

  wire width 1 $11

  wire width 1 $12

  wire width 13 $13

  wire width 13 $14

  wire width 1 $15

  wire width 6 $16

  wire width 1 $17

  wire width 1 $18

  wire width 1 $19

  wire width 1 $20

  wire width 17 $21

  wire width 1 $22

  wire width 1 $23

  wire width 6 $24

  wire width 1 $25

  wire width 1 $26

  wire width 1 $27

  wire width 1 $28

  wire width 1 $29

  wire width 1 $30

  wire width 1 $31

  wire width 1 $32

  wire width 16 $33

  wire width 1 $34

  wire width 16 $35

  wire width 1 $36

  wire width 16 $37

  wire width 1 $38

  wire width 16 $39

  wire width 1 $40

  wire width 16 $41

  wire width 1 $42

  wire width 16 $43

  wire width 1 $44

  wire width 16 $45

  wire width 1 $46

  wire width 16 $47

  wire width 1 $48

  wire width 16 $49

  wire width 1 $50

  wire width 16 $51

  wire width 1 $52

  wire width 16 $53

  wire width 1 $54

  wire width 16 $55

  wire width 1 $56

  wire width 16 $57

  wire width 1 $58

  wire width 16 $59

  wire width 1 $60

  wire width 16 $61

  wire width 1 $62

  wire width 16 $63

  wire width 6 $64

  wire width 1 $65

  wire width 1 $66

  wire width 16 $67

  wire width 16 $68

  wire width 16 $69

  wire width 1 $70

  wire width 16 $71

  wire width 16 $72

  wire width 16 $73

  wire width 1 $74

  wire width 16 $75

  wire width 16 $76

  wire width 16 $77

  wire width 1 $78

  wire width 16 $79

  wire width 16 $80

  wire width 16 $81

  wire width 1 $82

  wire width 16 $83

  wire width 16 $84

  wire width 16 $85

  wire width 1 $86

  wire width 16 $87

  wire width 16 $88

  wire width 16 $89

  wire width 1 $90

  wire width 16 $91

  wire width 16 $92

  wire width 16 $93

  wire width 1 $94

  wire width 16 $95

  wire width 16 $96

  wire width 16 $97

  wire width 1 $98

  wire width 16 $99

  wire width 16 $100

  wire width 16 $101

  wire width 1 $102

  wire width 16 $103

  wire width 16 $104

  wire width 16 $105

  wire width 1 $106

  wire width 16 $107

  wire width 16 $108

  wire width 16 $109

  wire width 1 $110

  wire width 16 $111

  wire width 16 $112

  wire width 16 $113

  wire width 1 $114

  wire width 16 $115

  wire width 16 $116

  wire width 16 $117

  wire width 1 $118

  wire width 16 $119

  wire width 16 $120

  wire width 16 $121

  wire width 1 $122

  wire width 16 $123

  wire width 16 $124

  wire width 16 $125

  wire width 1 $126

  wire width 16 $127

  wire width 16 $128

  wire width 16 $129

  wire width 16 $130

  wire width 16 $131

  wire width 1 $132

  wire width 1 $133

  wire width 6 $134

  wire width 1 $135

  wire width 1 $136

  wire width 1 $137

  wire width 1 $138

  wire width 1 $139

  wire width 12 $140

  wire width 12 $141

  wire width 1 $142

  wire width 16 $143

  wire width 1 $144

  wire width 12 $145

  wire width 12 $146

  wire width 1 $147

  wire width 1 $148

  wire width 1 $149

  wire width 1 $150

  wire width 1 $151

  wire width 1 $152

  wire width 1 $153

  wire width 1 $154

  wire width 1 $155

  wire width 1 $156

  wire width 16 $157

  wire width 16 $158

  wire width 16 $159

  wire width 16 $160

  wire width 13 $161

  wire width 1 $162

  wire width 1 $163

  wire width 1 $164

  wire width 1 $165

  wire width 1 $166

  wire width 1 $167

  wire width 1 $168

  wire width 1 $169

  wire width 1 $170

  wire width 1 $171

  wire width 1 $172

  wire width 1 $173

  wire width 12 $174

  wire width 1 $175

  wire width 1 $176

  wire width 1 $177

  wire width 1 $178

  wire width 16 $179

  wire width 16 $180

  wire width 16 $181

  wire width 16 $182

  wire width 1 $183

  wire width 1 $184

  wire width 1 $185

  wire width 1 $186

  wire width 1 $187

  wire width 1 $188

  wire width 1 $189

  wire width 1 $190

  wire width 1 $191

  wire width 1 $192

  wire width 1 $193

  wire width 1 $194

  wire width 1 $195

  wire width 1 $196

  wire width 1 $197

  wire width 1 $198

  wire width 1 $199

  wire width 1 $200

  wire width 1 $201

  wire width 1 $202

  wire width 1 $203

  wire width 11 $204

  wire width 11 $205

  wire width 12 $206

  wire width 1 $207

  wire width 1 $208

  wire width 16 $209

  wire width 3 $210

  wire width 5 $211

  wire width 1 $212

  wire width 16 $213

  wire width 16 $214

  wire width 16 $215

  wire width 16 $216

  wire width 16 $217

  wire width 16 $218

  wire width 16 $219

  wire width 16 $220

  wire width 16 $221

  wire width 16 $222

  wire width 16 $223

  wire width 16 $224

  wire width 16 $225

  wire width 16 $226

  wire width 16 $227

  wire width 16 $228

  wire width 16 $229

  wire width 1 $230

  wire width 1 $231

  wire width 16 $232

  wire width 1 $233

  wire width 1 $234

  wire width 8 $235

  wire width 1 $236

  wire width 8 $237

  wire width 5 $238

  wire width 1 $239

  wire width 1 $240

  wire width 16 $241

  wire width 16 $242

  wire width 16 $243

  wire width 16 $244

  wire width 16 $245

  wire width 16 $246

  wire width 16 $247

  wire width 16 $248

  wire width 16 $249

  wire width 16 $250

  wire width 16 $251

  wire width 16 $252

  wire width 16 $253

  wire width 16 $254

  wire width 16 $255

  wire width 16 $256

  wire width 1 $257

  wire width 5 $258

  wire width 1 $259

  wire width 5 $260

  wire width 1 $261

  wire width 15 $262

  wire width 15 $263

  wire width 8 $264

  wire width 1 $265

  wire width 1 $266

  wire width 1 $267

  wire width 1 $268

  wire width 1 $269

  wire width 1 $270

  wire width 8 $271

  wire width 11 $272

  wire width 12 $273

  wire width 11 $274

  wire width 1 $275

  wire width 11 $276

  wire width 1 $277

  wire width 1 $278

  wire width 11 $279

  wire width 1 $280

  wire width 1 $281

  wire width 13 $282

  wire width 1 $283

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:140"
  cell \fls_eth_mac_prim.desc \desc
    connect \eth_tx_clk \eth_tx_clk [0]
    connect \eth_tx_rst \eth_tx_rst [0]
    connect \r_rdy \r_rdy [0]
    connect \r_data \r_data [14:0]
    connect \w_en \w_en [0]
    connect \r_en \r_en [0]
    connect \w_port__data \w_data [14:0]
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:323"
  cell \fls_eth_mac_prim.desc_rx \desc_rx
    connect \clk \clk [0]
    connect \rst \rst [0]
    connect \eth_rx_clk \eth_rx_clk [0]
    connect \eth_rx_rst \eth_rx_rst [0]
    connect \w_rdy \w_rdy [0]
    connect \r_rdy \r_rdy$95 [0]
    connect \r_data \r_data$97 [12:0]
    connect \r_en \r_en$110 [0]
    connect \w_en \w_en$111 [0]
    connect \w_port__data \w_data$114 [12:0]
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:166"
  cell \fls_eth_mac_prim.U$4 \U$4
    connect \clk \clk [0]
    connect \rst \rst [0]
    connect \pk_level \pk_level [11:0]
    connect \stage1 \level_s [11:0]
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:174"
  cell \fls_eth_mac_prim.U$5 \U$5
    connect \clk \clk [0]
    connect \rst \rst [0]
    connect \cdc_ack_tog \cdc_ack_tog [0]
    connect \stage1 \ack_s [0]
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:221"
  cell \fls_eth_mac_prim.U$6 \U$6
    connect \eth_tx_clk \eth_tx_clk [0]
    connect \eth_tx_rst \eth_tx_rst [0]
    connect \req_tog \req_tog [0]
    connect \stage1 \req_s [0]
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:84"
  cell $ne $284
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 12
    parameter \B_WIDTH 12
    parameter \Y_WIDTH 1
    connect \A \pk_level [11:0]
    connect \B 12'100000000000
    connect \Y $1
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:84"
  cell $and $285
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \pkt_w_en [0]
    connect \B $1 [0]
    connect \Y $2
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:131"
  cell $add $286
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 12
    connect \A \pk_produce [10:0]
    connect \B 1'1
    connect \Y $3
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:133"
  cell $add $287
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 12
    connect \A \pk_consume [10:0]
    connect \B 1'1
    connect \Y $4
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:84"
  cell $ne $288
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 12
    parameter \B_WIDTH 12
    parameter \Y_WIDTH 1
    connect \A \pk_level [11:0]
    connect \B 12'100000000000
    connect \Y $5
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:84"
  cell $and $289
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \pkt_w_en [0]
    connect \B $5 [0]
    connect \Y $6
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:134"
  cell $not $290
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \pkt_r_en [0]
    connect \Y $7
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:134"
  cell $and $291
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $6 [0]
    connect \B $7 [0]
    connect \Y $8
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:84"
  cell $ne $292
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 12
    parameter \B_WIDTH 12
    parameter \Y_WIDTH 1
    connect \A \pk_level [11:0]
    connect \B 12'100000000000
    connect \Y $9
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:84"
  cell $and $293
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \pkt_w_en [0]
    connect \B $9 [0]
    connect \Y $10
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:136"
  cell $not $294
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $10 [0]
    connect \Y $11
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:136"
  cell $and $295
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \pkt_r_en [0]
    connect \B $11 [0]
    connect \Y $12
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:135"
  cell $add $296
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 12
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 13
    connect \A \pk_level [11:0]
    connect \B 1'1
    connect \Y $13
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:137"
  cell $sub $297
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 12
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 13
    connect \A \pk_level [11:0]
    connect \B 1'1
    connect \Y $14
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:257"
  cell $ne $298
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \req_s [0]
    connect \B \req_d [0]
    connect \Y $15
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:275"
  cell $sub $299
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 6
    connect \A \n_left [4:0]
    connect \B 1'1
    connect \Y $16
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:276"
  cell $eq $300
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \n_left [4:0]
    connect \B 1'1
    connect \Y $17
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:277"
  cell $not $301
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \cdc_ack_tog [0]
    connect \Y $18
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:284"
  cell $ge $302
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 12
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 1
    connect \A \pk_level [11:0]
    connect \B \frame_len [15:0]
    connect \Y $19
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:290"
  cell $ne $303
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 0
    parameter \Y_WIDTH 1
    connect \A \remaining [15:0]
    connect \B {  }
    connect \Y $20
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:291"
  cell $sub $304
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 17
    connect \A \remaining [15:0]
    connect \B 1'1
    connect \Y $21
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:303"
  cell $and $305
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \rd_v2 [0]
    connect \B \rd_last [0]
    connect \Y $22
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:310"
  cell $eq $306
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 0
    parameter \Y_WIDTH 1
    connect \A \ifg [4:0]
    connect \B {  }
    connect \Y $23
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:313"
  cell $sub $307
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 6
    connect \A \ifg [4:0]
    connect \B 1'1
    connect \Y $24
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:170"
  cell $lt $308
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 12
    parameter \B_WIDTH 11
    parameter \Y_WIDTH 1
    connect \A \level_s [11:0]
    connect \B 11'11111000000
    connect \Y $25
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:175"
  cell $eq $309
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \ack_s [0]
    connect \B \req_tog [0]
    connect \Y $26
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:175"
  cell $and $310
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \commit_active [0]
    connect \B $26 [0]
    connect \Y $27
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:191"
  cell $not $311
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \commit_active [0]
    connect \Y $28
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:191"
  cell $and $312
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \pend_desc [0]
    connect \B $28 [0]
    connect \Y $29
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:200"
  cell $not $313
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \commit_active [0]
    connect \Y $30
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:200"
  cell $and $314
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \in_v [0]
    connect \B $30 [0]
    connect \Y $31
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $315
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 0
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B {  }
    connect \Y $32
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $316
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $33
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $317
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 1'1
    connect \Y $34
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $318
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $35
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $319
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 2
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 2'10
    connect \Y $36
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $320
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $37
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $321
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 2
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 2'11
    connect \Y $38
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $322
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $39
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $323
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 3'100
    connect \Y $40
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $324
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $41
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $325
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 3'101
    connect \Y $42
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $326
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $43
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $327
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 3'110
    connect \Y $44
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $328
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $45
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $329
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 3'111
    connect \Y $46
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $330
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $47
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $331
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1000
    connect \Y $48
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $332
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $49
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $333
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1001
    connect \Y $50
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $334
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $51
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $335
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1010
    connect \Y $52
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $336
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $53
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $337
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1011
    connect \Y $54
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $338
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $55
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $339
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1100
    connect \Y $56
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $340
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $57
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $341
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1101
    connect \Y $58
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $342
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $59
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $343
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1110
    connect \Y $60
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $344
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $61
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $345
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1111
    connect \Y $62
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:193"
  cell $or $346
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'1000000000000000
    connect \B { 1'0 \desc_word [14:0] }
    connect \Y $63
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:195"
  cell $add $347
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 6
    connect \A \cnt [4:0]
    connect \B 1'1
    connect \Y $64
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:188"
  cell $not $348
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \req_tog [0]
    connect \Y $65
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $349
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 0
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B {  }
    connect \Y $66
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $350
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $67
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $351
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $67 [15:0]
    connect \Y $68
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $352
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $68 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $69
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $353
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 1'1
    connect \Y $70
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $354
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $71
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $355
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $71 [15:0]
    connect \Y $72
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $356
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $72 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $73
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $357
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 2
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 2'10
    connect \Y $74
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $358
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $75
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $359
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $75 [15:0]
    connect \Y $76
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $360
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $76 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $77
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $361
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 2
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 2'11
    connect \Y $78
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $362
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $79
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $363
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $79 [15:0]
    connect \Y $80
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $364
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $80 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $81
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $365
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 3'100
    connect \Y $82
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $366
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $83
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $367
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $83 [15:0]
    connect \Y $84
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $368
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $84 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $85
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $369
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 3'101
    connect \Y $86
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $370
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $87
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $371
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $87 [15:0]
    connect \Y $88
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $372
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $88 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $89
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $373
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 3'110
    connect \Y $90
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $374
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $91
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $375
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $91 [15:0]
    connect \Y $92
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $376
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $92 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $93
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $377
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 3'111
    connect \Y $94
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $378
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $95
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $379
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $95 [15:0]
    connect \Y $96
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $380
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $96 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $97
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $381
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1000
    connect \Y $98
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $382
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $99
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $383
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $99 [15:0]
    connect \Y $100
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $384
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $100 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $101
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $385
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1001
    connect \Y $102
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $386
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $103
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $387
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $103 [15:0]
    connect \Y $104
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $388
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $104 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $105
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $389
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1010
    connect \Y $106
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $390
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $107
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $391
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $107 [15:0]
    connect \Y $108
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $392
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $108 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $109
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $393
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1011
    connect \Y $110
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $394
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $111
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $395
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $111 [15:0]
    connect \Y $112
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $396
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $112 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $113
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $397
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1100
    connect \Y $114
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $398
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $115
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $399
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $115 [15:0]
    connect \Y $116
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $400
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $116 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $117
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $401
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1101
    connect \Y $118
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $402
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $119
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $403
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $119 [15:0]
    connect \Y $120
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $404
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $120 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $121
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $405
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1110
    connect \Y $122
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $406
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $123
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $407
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $123 [15:0]
    connect \Y $124
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $408
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $124 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $125
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:184"
  cell $eq $409
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1111
    connect \Y $126
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $shl $410
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \in_last [0]
    connect \B 4'1000
    connect \Y $127
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $411
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A 16'0000000000000000
    connect \B $127 [15:0]
    connect \Y $128
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:201"
  cell $or $412
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $128 [15:0]
    connect \B { 8'00000000 \in_byte [7:0] }
    connect \Y $129
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:203"
  cell $add $413
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 15
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 16
    connect \A \w_len [14:0]
    connect \B 1'1
    connect \Y $130
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:205"
  cell $add $414
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 15
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 16
    connect \A \w_len [14:0]
    connect \B 1'1
    connect \Y $131
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:207"
  cell $eq $415
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 1
    connect \A \cnt [4:0]
    connect \B 4'1111
    connect \Y $132
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:188"
  cell $not $416
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \req_tog [0]
    connect \Y $133
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:210"
  cell $add $417
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 5
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 6
    connect \A \cnt [4:0]
    connect \B 1'1
    connect \Y $134
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:212"
  cell $and $418
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \mac_tx_w_en [0]
    connect \B \mac_tx_w_ready [0]
    connect \Y $135
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:216"
  cell $not $419
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \mac_tx_w_ready [0]
    connect \Y $136
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:216"
  cell $and $420
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \mac_tx_w_en [0]
    connect \B $136 [0]
    connect \Y $137
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:359"
  cell $lt $421
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 11
    parameter \Y_WIDTH 1
    connect \A \issue [10:0]
    connect \B \r_len [10:0]
    connect \Y $138
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:366"
  cell $or $422
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \rp__data [8]
    connect \B \err_l [0]
    connect \Y $139
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:367"
  cell $add $423
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 12
    connect \A \out_i [10:0]
    connect \B 1'1
    connect \Y $140
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:369"
  cell $add $424
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 12
    connect \A \out_i [10:0]
    connect \B 1'1
    connect \Y $141
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:369"
  cell $eq $425
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 12
    parameter \B_WIDTH 11
    parameter \Y_WIDTH 1
    connect \A $141 [11:0]
    connect \B \r_len [10:0]
    connect \Y $142
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:376"
  cell $shl $426
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \r_data$97 [12]
    connect \B 4'1011
    connect \Y $143
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:383"
  cell $lt $427
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 11
    parameter \Y_WIDTH 1
    connect \A \issue [10:0]
    connect \B \r_len [10:0]
    connect \Y $144
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:384"
  cell $add $428
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 12
    connect \A \issue [10:0]
    connect \B 1'1
    connect \Y $145
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:385"
  cell $sub $429
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 12
    connect \A \r_len [10:0]
    connect \B 1'1
    connect \Y $146
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:385"
  cell $eq $430
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 12
    parameter \Y_WIDTH 1
    connect \A \out_i [10:0]
    connect \B $146 [11:0]
    connect \Y $147
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:385"
  cell $and $431
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \issued [0]
    connect \B $147 [0]
    connect \Y $148
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:173"
  cell $not $432
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \commit_active [0]
    connect \Y $149
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:173"
  cell $not $433
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \pend_desc [0]
    connect \Y $150
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:173"
  cell $and $434
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $149 [0]
    connect \B $150 [0]
    connect \Y $151
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:173"
  cell $and $435
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $151 [0]
    connect \B \space_ok_r [0]
    connect \Y \mac_tx_w_ready
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:257"
  cell $ne $436
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \req_s [0]
    connect \B \req_d [0]
    connect \Y $152
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:289"
  cell $ne $437
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 0
    parameter \Y_WIDTH 1
    connect \A \remaining [15:0]
    connect \B {  }
    connect \Y $153
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:331"
  cell $not $438
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \drop [0]
    connect \Y $154
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:331"
  cell $and $439
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \mac_rx_dv_i [0]
    connect \B $154 [0]
    connect \Y $155
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:341"
  cell $ne $440
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 0
    parameter \Y_WIDTH 1
    connect \A \w_idx [10:0]
    connect \B {  }
    connect \Y $156
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:333"
  cell $shl $441
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \w_sel [0]
    connect \B 4'1011
    connect \Y $157
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:333"
  cell $or $442
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $157 [15:0]
    connect \B { 5'00000 \w_idx [10:0] }
    connect \Y $158
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:334"
  cell $shl $443
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \mac_rx_err_i [0]
    connect \B 4'1000
    connect \Y $159
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:334"
  cell $or $444
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $159 [15:0]
    connect \B { 8'00000000 \mac_rx_byte_i [7:0] }
    connect \Y $160
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:357"
  cell $add $445
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 12
    parameter \B_WIDTH 11
    parameter \Y_WIDTH 13
    connect \A \base [11:0]
    connect \B \issue [10:0]
    connect \Y $161
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:357"
  cell $lt $446
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 11
    parameter \Y_WIDTH 1
    connect \A \issue [10:0]
    connect \B \r_len [10:0]
    connect \Y \rp__en
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_dsl.py:486"
  cell $eq $447
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 0
    parameter \Y_WIDTH 1
    connect \A \mac_tx_fsm_state [2:0]
    connect \B {  }
    connect \Y $162
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_dsl.py:486"
  cell $eq $448
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \mac_tx_fsm_state [2:0]
    connect \B 1'1
    connect \Y $163
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_dsl.py:486"
  cell $eq $449
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 2
    parameter \Y_WIDTH 1
    connect \A \mac_tx_fsm_state [2:0]
    connect \B 2'10
    connect \Y $164
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_dsl.py:486"
  cell $eq $450
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 2
    parameter \Y_WIDTH 1
    connect \A \mac_tx_fsm_state [2:0]
    connect \B 2'11
    connect \Y $165
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_dsl.py:486"
  cell $eq $451
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \mac_tx_fsm_state [2:0]
    connect \B 3'100
    connect \Y $166
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_dsl.py:486"
  cell $eq $452
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \mac_tx_fsm_state [2:0]
    connect \B 3'101
    connect \Y $167
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_dsl.py:486"
  cell $eq $453
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \mac_tx_fsm_state [2:0]
    connect \B 3'110
    connect \Y $168
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_dsl.py:486"
  cell $eq $454
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 0
    parameter \Y_WIDTH 1
    connect \A \mac_rx_rd_state [0]
    connect \B {  }
    connect \Y $169
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_dsl.py:486"
  cell $eq $455
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \mac_rx_rd_state [0]
    connect \B 1'1
    connect \Y $170
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:331"
  cell $not $456
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \drop [0]
    connect \Y $171
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:331"
  cell $and $457
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \mac_rx_dv_i [0]
    connect \B $171 [0]
    connect \Y $172
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:341"
  cell $ne $458
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 0
    parameter \Y_WIDTH 1
    connect \A \w_idx [10:0]
    connect \B {  }
    connect \Y $173
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:337"
  cell $add $459
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 12
    connect \A \w_idx [10:0]
    connect \B 1'1
    connect \Y $174
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:338"
  cell $or $460
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \w_err [0]
    connect \B \mac_rx_err_i [0]
    connect \Y $175
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:339"
  cell $ge $461
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 11
    parameter \B_WIDTH 11
    parameter \Y_WIDTH 1
    connect \A \w_idx [10:0]
    connect \B 11'11111111111
    connect \Y $176
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:343"
  cell $not $462
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \drop [0]
    connect \Y $177
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:343"
  cell $and $463
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $177 [0]
    connect \B \w_rdy [0]
    connect \Y $178
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:346"
  cell $shl $464
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \w_sel [0]
    connect \B 4'1100
    connect \Y $179
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:346"
  cell $shl $465
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 4
    parameter \Y_WIDTH 16
    connect \A \w_err [0]
    connect \B 4'1011
    connect \Y $180
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:346"
  cell $or $466
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $179 [15:0]
    connect \B $180 [15:0]
    connect \Y $181
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:346"
  cell $or $467
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 16
    parameter \B_WIDTH 16
    parameter \Y_WIDTH 16
    connect \A $181 [15:0]
    connect \B { 5'00000 \w_idx [10:0] }
    connect \Y $182
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:348"
  cell $not $468
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \w_sel [0]
    connect \Y $183
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:84"
  cell $ne $469
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 12
    parameter \B_WIDTH 12
    parameter \Y_WIDTH 1
    connect \A \pk_level [11:0]
    connect \B 12'100000000000
    connect \Y $184
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:84"
  cell $and $470
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \pkt_w_en [0]
    connect \B $184 [0]
    connect \Y $185
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:103"
  cell \DP16KD \pkt_bram
    parameter \DATA_WIDTH_A 9
    parameter \DATA_WIDTH_B 9
    parameter \REGMODE_A "NOREG"
    parameter \REGMODE_B "NOREG"
    parameter \RESETMODE "ASYNC"
    parameter \ASYNC_RESET_RELEASE "ASYNC"
    parameter \CSDECODE_A "0b000"
    parameter \CSDECODE_B "0b000"
    parameter \CLKAMUX "CLKA"
    parameter \CLKBMUX "CLKB"
    parameter \WRITEMODE_A "READBEFOREWRITE"
    parameter \WRITEMODE_B "READBEFOREWRITE"
    parameter \GSR "AUTO"
    connect \CLKA \eth_tx_clk [0]
    connect \WEA $185 [0]
    connect \CEA 1'1
    connect \OCEA 1'1
    connect \RSTA 1'0
    connect \CSA0 1'0
    connect \CSA1 1'0
    connect \CSA2 1'0
    connect \ADA0 \pk_produce [0]
    connect \ADA1 \pk_produce [1]
    connect \ADA2 \pk_produce [2]
    connect \ADA3 \pk_produce [3]
    connect \ADA4 \pk_produce [4]
    connect \ADA5 \pk_produce [5]
    connect \ADA6 \pk_produce [6]
    connect \ADA7 \pk_produce [7]
    connect \ADA8 \pk_produce [8]
    connect \ADA9 \pk_produce [9]
    connect \ADA10 \pk_produce [10]
    connect \ADA11 1'0
    connect \ADA12 1'0
    connect \ADA13 1'0
    connect \DIA0 \pkt_w_data [0]
    connect \DIA1 \pkt_w_data [1]
    connect \DIA2 \pkt_w_data [2]
    connect \DIA3 \pkt_w_data [3]
    connect \DIA4 \pkt_w_data [4]
    connect \DIA5 \pkt_w_data [5]
    connect \DIA6 \pkt_w_data [6]
    connect \DIA7 \pkt_w_data [7]
    connect \DIA8 \pkt_w_data [8]
    connect \DIA9 1'0
    connect \DIA10 1'0
    connect \DIA11 1'0
    connect \DIA12 1'0
    connect \DIA13 1'0
    connect \DIA14 1'0
    connect \DIA15 1'0
    connect \DIA16 1'0
    connect \DIA17 1'0
    connect \CLKB \eth_tx_clk [0]
    connect \WEB 1'0
    connect \CEB 1'1
    connect \OCEB 1'1
    connect \RSTB 1'0
    connect \CSB0 1'0
    connect \CSB1 1'0
    connect \CSB2 1'0
    connect \ADB0 \pk_consume [0]
    connect \ADB1 \pk_consume [1]
    connect \ADB2 \pk_consume [2]
    connect \ADB3 \pk_consume [3]
    connect \ADB4 \pk_consume [4]
    connect \ADB5 \pk_consume [5]
    connect \ADB6 \pk_consume [6]
    connect \ADB7 \pk_consume [7]
    connect \ADB8 \pk_consume [8]
    connect \ADB9 \pk_consume [9]
    connect \ADB10 \pk_consume [10]
    connect \ADB11 1'0
    connect \ADB12 1'0
    connect \ADB13 1'0
    connect \DIB0 1'0
    connect \DIB1 1'0
    connect \DIB2 1'0
    connect \DIB3 1'0
    connect \DIB4 1'0
    connect \DIB5 1'0
    connect \DIB6 1'0
    connect \DIB7 1'0
    connect \DIB8 1'0
    connect \DIB9 1'0
    connect \DIB10 1'0
    connect \DIB11 1'0
    connect \DIB12 1'0
    connect \DIB13 1'0
    connect \DIB14 1'0
    connect \DIB15 1'0
    connect \DIB16 1'0
    connect \DIB17 1'0
    connect \DOB0 $186
    connect \DOB1 $187
    connect \DOB2 $188
    connect \DOB3 $189
    connect \DOB4 $190
    connect \DOB5 $191
    connect \DOB6 $192
    connect \DOB7 $193
    connect \DOB8 $194
    connect \DOB9 $195
    connect \DOB10 $196
    connect \DOB11 $197
    connect \DOB12 $198
    connect \DOB13 $199
    connect \DOB14 $200
    connect \DOB15 $201
    connect \DOB16 $202
    connect \DOB17 $203
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:317"
  cell $meminit_v2 $471
    parameter \MEMID "\\rx_mem"
    parameter \ABITS 0
    parameter \WIDTH 9
    parameter \WORDS 4096
    parameter \PRIORITY 0
    connect \ADDR {  }
    connect \DATA 36864'000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000
    connect \EN 9'111111111
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:402"
  cell $memwr_v2 $472
    parameter \MEMID "\\rx_mem"
    parameter \ABITS 12
    parameter \WIDTH 9
    parameter \CLK_ENABLE 1
    parameter \CLK_POLARITY 1
    parameter \PORTID 0
    parameter \PRIORITY_MASK 0
    connect \ADDR \wp__addr [11:0]
    connect \DATA \wp__data [8:0]
    connect \EN { \wp__en [0] \wp__en [0] \wp__en [0] \wp__en [0] \wp__en [0] \wp__en [0] \wp__en [0] \wp__en [0] \wp__en [0] }
    connect \CLK \eth_rx_clk [0]
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:241"
  cell $memrd_v2 $473
    parameter \MEMID "\\rx_mem"
    parameter \ABITS 12
    parameter \WIDTH 9
    parameter \TRANSPARENCY_MASK 1'0
    parameter \COLLISION_X_MASK 1'0
    parameter \ARST_VALUE 9'xxxxxxxxx
    parameter \SRST_VALUE 9'xxxxxxxxx
    parameter \INIT_VALUE 9'xxxxxxxxx
    parameter \CE_OVER_SRST 0
    parameter \CLK_ENABLE 1
    parameter \CLK_POLARITY 1
    connect \ADDR $161 [11:0]
    connect \DATA \rp__data
    connect \ARST 1'0
    connect \SRST 1'0
    connect \EN \rp__en [0]
    connect \CLK \clk [0]
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:78"
  process $474
    assign $204 [10:0] \pk_produce [10:0]
    switch $2 [0]
      case 1'1
        assign $204 [10:0] $3 [10:0]
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $204 [10:0] 11'00000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:78"
  cell $dff $475
    parameter \WIDTH 11
    parameter \CLK_POLARITY 1
    connect \D $204 [10:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \pk_produce
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:79"
  process $476
    assign $205 [10:0] \pk_consume [10:0]
    switch \pkt_r_en [0]
      case 1'1
        assign $205 [10:0] $4 [10:0]
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $205 [10:0] 11'00000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:79"
  cell $dff $477
    parameter \WIDTH 11
    parameter \CLK_POLARITY 1
    connect \D $205 [10:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \pk_consume
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:80"
  process $478
    assign $206 [11:0] \pk_level [11:0]
    switch { $12 [0] $8 [0] }
      case 2'-1
        assign $206 [11:0] $13 [11:0]
      case 2'1-
        assign $206 [11:0] $14 [11:0]
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $206 [11:0] 12'000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:80"
  cell $dff $479
    parameter \WIDTH 12
    parameter \CLK_POLARITY 1
    connect \D $206 [11:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \pk_level
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:57"
  process $480
    assign $207 [0] 1'0
    switch \eth_tx_rst [0]
      case 1'1
        assign $207 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:57"
  cell $dff $481
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $207 [0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \mac_tx_err
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:56"
  process $482
    assign $208 [0] 1'0
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
      case 3'001
      case 3'101
        assign $208 [0] \rd_v2 [0]
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $208 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:56"
  cell $dff $483
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $208 [0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \mac_tx_en
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:239"
  process $484
    assign $209 [15:0] \frame_len [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
        switch { $15 [0] \r_rdy [0] }
          case 2'-1
            assign $209 [15:0] { 1'0 \r_data [14:0] }
          case 2'1-
        end
      case 3'010
      case 3'011
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $209 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:239"
  cell $dff $485
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $209 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \frame_len
  end

  attribute \src "/usr/lib/python3.12/contextlib.py:144"
  process $486
    assign $210 [2:0] \mac_tx_fsm_state [2:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
        switch { $15 [0] \r_rdy [0] }
          case 2'-1
            assign $210 [2:0] 3'001
          case 2'1-
            assign $210 [2:0] 3'010
        end
      case 3'010
        assign $210 [2:0] 3'011
      case 3'011
        assign $210 [2:0] 3'100
      case 3'100
        switch $17 [0]
          case 1'1
            assign $210 [2:0] 3'000
          case
            assign $210 [2:0] 3'011
        end
      case 3'001
        switch \level_ok [0]
          case 1'1
            assign $210 [2:0] 3'101
        end
      case 3'101
        switch $22 [0]
          case 1'1
            assign $210 [2:0] 3'110
        end
      case 3'110
        switch $23 [0]
          case 1'1
            assign $210 [2:0] 3'000
          case
        end
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $210 [2:0] 3'000
    end
  end

  attribute \src "/usr/lib/python3.12/contextlib.py:144"
  cell $dff $487
    parameter \WIDTH 3
    parameter \CLK_POLARITY 1
    connect \D $210 [2:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \mac_tx_fsm_state
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:226"
  process $488
    assign $211 [4:0] \n_left [4:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
        switch { $15 [0] \r_rdy [0] }
          case 2'-1
          case 2'1-
            assign $211 [4:0] \cdc_n [4:0]
        end
      case 3'010
      case 3'011
      case 3'100
        assign $211 [4:0] $16 [4:0]
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $211 [4:0] 5'00000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:226"
  cell $dff $489
    parameter \WIDTH 5
    parameter \CLK_POLARITY 1
    connect \D $211 [4:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \n_left
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:222"
  process $490
    assign $212 [0] \req_d [0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
        switch { $15 [0] \r_rdy [0] }
          case 2'-1
          case 2'1-
            assign $212 [0] \req_s [0]
        end
      case 3'010
      case 3'011
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $212 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:222"
  cell $dff $491
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $212 [0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \req_d
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $492
    assign $213 [15:0] \dsh0 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $213 [15:0] \cdb0 [15:0]
      case 3'011
        assign $213 [15:0] \dsh1 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $213 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $493
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $213 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh0
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $494
    assign $214 [15:0] \dsh1 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $214 [15:0] \cdb1 [15:0]
      case 3'011
        assign $214 [15:0] \dsh2 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $214 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $495
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $214 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh1
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $496
    assign $215 [15:0] \dsh2 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $215 [15:0] \cdb2 [15:0]
      case 3'011
        assign $215 [15:0] \dsh3 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $215 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $497
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $215 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh2
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $498
    assign $216 [15:0] \dsh3 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $216 [15:0] \cdb3 [15:0]
      case 3'011
        assign $216 [15:0] \dsh4 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $216 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $499
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $216 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh3
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $500
    assign $217 [15:0] \dsh4 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $217 [15:0] \cdb4 [15:0]
      case 3'011
        assign $217 [15:0] \dsh5 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $217 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $501
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $217 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh4
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $502
    assign $218 [15:0] \dsh5 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $218 [15:0] \cdb5 [15:0]
      case 3'011
        assign $218 [15:0] \dsh6 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $218 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $503
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $218 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh5
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $504
    assign $219 [15:0] \dsh6 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $219 [15:0] \cdb6 [15:0]
      case 3'011
        assign $219 [15:0] \dsh7 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $219 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $505
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $219 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh6
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $506
    assign $220 [15:0] \dsh7 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $220 [15:0] \cdb7 [15:0]
      case 3'011
        assign $220 [15:0] \dsh8 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $220 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $507
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $220 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh7
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $508
    assign $221 [15:0] \dsh8 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $221 [15:0] \cdb8 [15:0]
      case 3'011
        assign $221 [15:0] \dsh9 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $221 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $509
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $221 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh8
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $510
    assign $222 [15:0] \dsh9 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $222 [15:0] \cdb9 [15:0]
      case 3'011
        assign $222 [15:0] \dsh10 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $222 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $511
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $222 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh9
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $512
    assign $223 [15:0] \dsh10 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $223 [15:0] \cdb10 [15:0]
      case 3'011
        assign $223 [15:0] \dsh11 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $223 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $513
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $223 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh10
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $514
    assign $224 [15:0] \dsh11 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $224 [15:0] \cdb11 [15:0]
      case 3'011
        assign $224 [15:0] \dsh12 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $224 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $515
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $224 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh11
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $516
    assign $225 [15:0] \dsh12 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $225 [15:0] \cdb12 [15:0]
      case 3'011
        assign $225 [15:0] \dsh13 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $225 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $517
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $225 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh12
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $518
    assign $226 [15:0] \dsh13 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $226 [15:0] \cdb13 [15:0]
      case 3'011
        assign $226 [15:0] \dsh14 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $226 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $519
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $226 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh13
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $520
    assign $227 [15:0] \dsh14 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $227 [15:0] \cdb14 [15:0]
      case 3'011
        assign $227 [15:0] \dsh15 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $227 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $521
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $227 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh14
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  process $522
    assign $228 [15:0] \dsh15 [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
        assign $228 [15:0] \cdb15 [15:0]
      case 3'011
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $228 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:231"
  cell $dff $523
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $228 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \dsh15
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:232"
  process $524
    assign $229 [15:0] \e_r [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
        assign $229 [15:0] \dsh0 [15:0]
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $229 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:232"
  cell $dff $525
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $229 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \e_r
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:69"
  process $526
    assign $230 [0] \cdc_ack_tog [0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
        switch $17 [0]
          case 1'1
            assign $230 [0] $18 [0]
          case
        end
      case 3'001
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $230 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:69"
  cell $dff $527
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $230 [0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \cdc_ack_tog
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:242"
  process $528
    assign $231 [0] \level_ok [0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
      case 3'001
        assign $231 [0] $19 [0]
      case 3'101
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $231 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:242"
  cell $dff $529
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $231 [0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \level_ok
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:241"
  process $530
    assign $232 [15:0] \remaining [15:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
      case 3'001
        switch \level_ok [0]
          case 1'1
            assign $232 [15:0] \frame_len [15:0]
        end
      case 3'101
        switch $20 [0]
          case 1'1
            assign $232 [15:0] $21 [15:0]
        end
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $232 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:241"
  cell $dff $531
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $232 [15:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \remaining
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:247"
  process $532
    assign $233 [0] \rd_v [0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
      case 3'001
      case 3'101
        assign $233 [0] \pkt_r_en [0]
        switch $22 [0]
          case 1'1
            assign $233 [0] 1'0
        end
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $233 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:247"
  cell $dff $533
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $233 [0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \rd_v
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:248"
  process $534
    assign $234 [0] \rd_v2 [0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
      case 3'001
      case 3'101
        assign $234 [0] \rd_v [0]
        switch $22 [0]
          case 1'1
            assign $234 [0] 1'0
        end
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $234 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:248"
  cell $dff $535
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $234 [0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \rd_v2
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:249"
  process $536
    assign $235 [7:0] \rd_byte [7:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
      case 3'001
      case 3'101
        assign $235 [7:0] { $193 [0] $192 [0] $191 [0] $190 [0] $189 [0] $188 [0] $187 [0] $186 [0] }
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $235 [7:0] 8'00000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:249"
  cell $dff $537
    parameter \WIDTH 8
    parameter \CLK_POLARITY 1
    connect \D $235 [7:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \rd_byte
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:250"
  process $538
    assign $236 [0] \rd_last [0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
      case 3'001
      case 3'101
        assign $236 [0] $194 [0]
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $236 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:250"
  cell $dff $539
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $236 [0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \rd_last
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:58"
  process $540
    assign $237 [7:0] \mac_tx_byte [7:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
      case 3'001
      case 3'101
        assign $237 [7:0] \rd_byte [7:0]
      case 3'110
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $237 [7:0] 8'00000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:58"
  cell $dff $541
    parameter \WIDTH 8
    parameter \CLK_POLARITY 1
    connect \D $237 [7:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \mac_tx_byte
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:240"
  process $542
    assign $238 [4:0] \ifg [4:0]
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
      case 3'001
      case 3'101
        switch $22 [0]
          case 1'1
            assign $238 [4:0] 5'01011
        end
      case 3'110
        switch $23 [0]
          case 1'1
          case
            assign $238 [4:0] $24 [4:0]
        end
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $238 [4:0] 5'00000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:240"
  cell $dff $543
    parameter \WIDTH 5
    parameter \CLK_POLARITY 1
    connect \D $238 [4:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \ifg
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:169"
  process $544
    assign $239 [0] $25 [0]
    switch \rst [0]
      case 1'1
        assign $239 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:169"
  cell $dff $545
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $239 [0]
    connect \CLK \clk [0]
    connect \Q \space_ok_r
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:151"
  process $546
    assign $240 [0] \commit_active [0]
    switch $27 [0]
      case 1'1
        assign $240 [0] 1'0
    end
    switch { $31 [0] $29 [0] }
      case 2'-1
        assign $240 [0] 1'1
      case 2'1-
        switch $132 [0]
          case 1'1
            assign $240 [0] 1'1
          case
        end
    end
    switch \rst [0]
      case 1'1
        assign $240 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:151"
  cell $dff $547
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $240 [0]
    connect \CLK \clk [0]
    connect \Q \commit_active
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $548
    assign $241 [15:0] \cdb0 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $32 [0]
          case 1'1
            assign $241 [15:0] $33 [15:0]
        end
      case 2'1-
        switch $66 [0]
          case 1'1
            assign $241 [15:0] $69 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $241 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $549
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $241 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb0
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $550
    assign $242 [15:0] \cdb1 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $34 [0]
          case 1'1
            assign $242 [15:0] $35 [15:0]
        end
      case 2'1-
        switch $70 [0]
          case 1'1
            assign $242 [15:0] $73 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $242 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $551
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $242 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb1
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $552
    assign $243 [15:0] \cdb2 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $36 [0]
          case 1'1
            assign $243 [15:0] $37 [15:0]
        end
      case 2'1-
        switch $74 [0]
          case 1'1
            assign $243 [15:0] $77 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $243 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $553
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $243 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb2
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $554
    assign $244 [15:0] \cdb3 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $38 [0]
          case 1'1
            assign $244 [15:0] $39 [15:0]
        end
      case 2'1-
        switch $78 [0]
          case 1'1
            assign $244 [15:0] $81 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $244 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $555
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $244 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb3
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $556
    assign $245 [15:0] \cdb4 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $40 [0]
          case 1'1
            assign $245 [15:0] $41 [15:0]
        end
      case 2'1-
        switch $82 [0]
          case 1'1
            assign $245 [15:0] $85 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $245 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $557
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $245 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb4
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $558
    assign $246 [15:0] \cdb5 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $42 [0]
          case 1'1
            assign $246 [15:0] $43 [15:0]
        end
      case 2'1-
        switch $86 [0]
          case 1'1
            assign $246 [15:0] $89 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $246 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $559
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $246 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb5
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $560
    assign $247 [15:0] \cdb6 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $44 [0]
          case 1'1
            assign $247 [15:0] $45 [15:0]
        end
      case 2'1-
        switch $90 [0]
          case 1'1
            assign $247 [15:0] $93 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $247 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $561
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $247 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb6
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $562
    assign $248 [15:0] \cdb7 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $46 [0]
          case 1'1
            assign $248 [15:0] $47 [15:0]
        end
      case 2'1-
        switch $94 [0]
          case 1'1
            assign $248 [15:0] $97 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $248 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $563
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $248 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb7
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $564
    assign $249 [15:0] \cdb8 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $48 [0]
          case 1'1
            assign $249 [15:0] $49 [15:0]
        end
      case 2'1-
        switch $98 [0]
          case 1'1
            assign $249 [15:0] $101 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $249 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $565
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $249 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb8
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $566
    assign $250 [15:0] \cdb9 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $50 [0]
          case 1'1
            assign $250 [15:0] $51 [15:0]
        end
      case 2'1-
        switch $102 [0]
          case 1'1
            assign $250 [15:0] $105 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $250 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $567
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $250 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb9
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $568
    assign $251 [15:0] \cdb10 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $52 [0]
          case 1'1
            assign $251 [15:0] $53 [15:0]
        end
      case 2'1-
        switch $106 [0]
          case 1'1
            assign $251 [15:0] $109 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $251 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $569
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $251 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb10
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $570
    assign $252 [15:0] \cdb11 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $54 [0]
          case 1'1
            assign $252 [15:0] $55 [15:0]
        end
      case 2'1-
        switch $110 [0]
          case 1'1
            assign $252 [15:0] $113 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $252 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $571
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $252 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb11
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $572
    assign $253 [15:0] \cdb12 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $56 [0]
          case 1'1
            assign $253 [15:0] $57 [15:0]
        end
      case 2'1-
        switch $114 [0]
          case 1'1
            assign $253 [15:0] $117 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $253 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $573
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $253 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb12
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $574
    assign $254 [15:0] \cdb13 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $58 [0]
          case 1'1
            assign $254 [15:0] $59 [15:0]
        end
      case 2'1-
        switch $118 [0]
          case 1'1
            assign $254 [15:0] $121 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $254 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $575
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $254 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb13
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $576
    assign $255 [15:0] \cdb14 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $60 [0]
          case 1'1
            assign $255 [15:0] $61 [15:0]
        end
      case 2'1-
        switch $122 [0]
          case 1'1
            assign $255 [15:0] $125 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $255 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $577
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $255 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb14
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  process $578
    assign $256 [15:0] \cdb15 [15:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        switch $62 [0]
          case 1'1
            assign $256 [15:0] $63 [15:0]
        end
      case 2'1-
        switch $126 [0]
          case 1'1
            assign $256 [15:0] $129 [15:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $256 [15:0] 16'0000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:148"
  cell $dff $579
    parameter \WIDTH 16
    parameter \CLK_POLARITY 1
    connect \D $256 [15:0]
    connect \CLK \clk [0]
    connect \Q \cdb15
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:152"
  process $580
    assign $257 [0] \pend_desc [0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        assign $257 [0] 1'0
      case 2'1-
        switch \in_last [0]
          case 1'1
            assign $257 [0] 1'1
        end
    end
    switch \rst [0]
      case 1'1
        assign $257 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:152"
  cell $dff $581
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $257 [0]
    connect \CLK \clk [0]
    connect \Q \pend_desc
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:149"
  process $582
    assign $258 [4:0] \cdc_n [4:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        assign $258 [4:0] $64 [4:0]
      case 2'1-
        switch $132 [0]
          case 1'1
            assign $258 [4:0] 5'10000
          case
        end
    end
    switch \rst [0]
      case 1'1
        assign $258 [4:0] 5'00000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:149"
  cell $dff $583
    parameter \WIDTH 5
    parameter \CLK_POLARITY 1
    connect \D $258 [4:0]
    connect \CLK \clk [0]
    connect \Q \cdc_n
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:150"
  process $584
    assign $259 [0] \req_tog [0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        assign $259 [0] $65 [0]
      case 2'1-
        switch $132 [0]
          case 1'1
            assign $259 [0] $133 [0]
          case
        end
    end
    switch \rst [0]
      case 1'1
        assign $259 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:150"
  cell $dff $585
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $259 [0]
    connect \CLK \clk [0]
    connect \Q \req_tog
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:146"
  process $586
    assign $260 [4:0] \cnt [4:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
        assign $260 [4:0] 5'00000
      case 2'1-
        switch $132 [0]
          case 1'1
            assign $260 [4:0] 5'00000
          case
            assign $260 [4:0] $134 [4:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $260 [4:0] 5'00000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:146"
  cell $dff $587
    parameter \WIDTH 5
    parameter \CLK_POLARITY 1
    connect \D $260 [4:0]
    connect \CLK \clk [0]
    connect \Q \cnt
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:161"
  process $588
    assign $261 [0] \in_v [0]
    switch { $31 [0] $29 [0] }
      case 2'-1
      case 2'1-
        assign $261 [0] 1'0
    end
    switch $135 [0]
      case 1'1
        assign $261 [0] 1'1
    end
    switch \rst [0]
      case 1'1
        assign $261 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:161"
  cell $dff $589
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $261 [0]
    connect \CLK \clk [0]
    connect \Q \in_v
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:147"
  process $590
    assign $262 [14:0] \w_len [14:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
      case 2'1-
        assign $262 [14:0] $130 [14:0]
        switch \in_last [0]
          case 1'1
            assign $262 [14:0] 15'000000000000000
        end
    end
    switch \rst [0]
      case 1'1
        assign $262 [14:0] 15'000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:147"
  cell $dff $591
    parameter \WIDTH 15
    parameter \CLK_POLARITY 1
    connect \D $262 [14:0]
    connect \CLK \clk [0]
    connect \Q \w_len
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:153"
  process $592
    assign $263 [14:0] \desc_word [14:0]
    switch { $31 [0] $29 [0] }
      case 2'-1
      case 2'1-
        switch \in_last [0]
          case 1'1
            assign $263 [14:0] $131 [14:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $263 [14:0] 15'000000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:153"
  cell $dff $593
    parameter \WIDTH 15
    parameter \CLK_POLARITY 1
    connect \D $263 [14:0]
    connect \CLK \clk [0]
    connect \Q \desc_word
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:162"
  process $594
    assign $264 [7:0] \in_byte [7:0]
    switch $135 [0]
      case 1'1
        assign $264 [7:0] \mac_tx_w_data [7:0]
    end
    switch \rst [0]
      case 1'1
        assign $264 [7:0] 8'00000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:162"
  cell $dff $595
    parameter \WIDTH 8
    parameter \CLK_POLARITY 1
    connect \D $264 [7:0]
    connect \CLK \clk [0]
    connect \Q \in_byte
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:163"
  process $596
    assign $265 [0] \in_last [0]
    switch $135 [0]
      case 1'1
        assign $265 [0] \mac_tx_w_last [0]
    end
    switch \rst [0]
      case 1'1
        assign $265 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:163"
  cell $dff $597
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $265 [0]
    connect \CLK \clk [0]
    connect \Q \in_last
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:54"
  process $598
    assign $266 [0] \mac_tx_w_ovf [0]
    switch $137 [0]
      case 1'1
        assign $266 [0] 1'1
    end
    switch \rst [0]
      case 1'1
        assign $266 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:54"
  cell $dff $599
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $266 [0]
    connect \CLK \clk [0]
    connect \Q \mac_tx_w_ovf
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:356"
  process $600
    assign $267 [0] $138 [0]
    switch \rst [0]
      case 1'1
        assign $267 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:356"
  cell $dff $601
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $267 [0]
    connect \CLK \clk [0]
    connect \Q \issued
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:64"
  process $602
    assign $268 [0] 1'0
    switch \issued [0]
      case 1'1
        assign $268 [0] 1'1
    end
    switch \rst [0]
      case 1'1
        assign $268 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:64"
  cell $dff $603
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $268 [0]
    connect \CLK \clk [0]
    connect \Q \mac_rx_valid
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:66"
  process $604
    assign $269 [0] 1'0
    switch \issued [0]
      case 1'1
        switch $142 [0]
          case 1'1
            assign $269 [0] 1'1
        end
    end
    switch \rst [0]
      case 1'1
        assign $269 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:66"
  cell $dff $605
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $269 [0]
    connect \CLK \clk [0]
    connect \Q \mac_rx_last
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:67"
  process $606
    assign $270 [0] 1'0
    switch \issued [0]
      case 1'1
        assign $270 [0] $139 [0]
    end
    switch \rst [0]
      case 1'1
        assign $270 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:67"
  cell $dff $607
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $270 [0]
    connect \CLK \clk [0]
    connect \Q \mac_rx_err
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:65"
  process $608
    assign $271 [7:0] \mac_rx_byte [7:0]
    switch \issued [0]
      case 1'1
        assign $271 [7:0] \rp__data [7:0]
    end
    switch \rst [0]
      case 1'1
        assign $271 [7:0] 8'00000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:65"
  cell $dff $609
    parameter \WIDTH 8
    parameter \CLK_POLARITY 1
    connect \D $271 [7:0]
    connect \CLK \clk [0]
    connect \Q \mac_rx_byte
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:355"
  process $610
    assign $272 [10:0] \out_i [10:0]
    switch \issued [0]
      case 1'1
        assign $272 [10:0] $140 [10:0]
    end
    switch \mac_rx_rd_state [0]
      case 1'0
        switch \r_rdy$95 [0]
          case 1'1
            assign $272 [10:0] 11'00000000000
        end
      case 1'1
    end
    switch \rst [0]
      case 1'1
        assign $272 [10:0] 11'00000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:355"
  cell $dff $611
    parameter \WIDTH 11
    parameter \CLK_POLARITY 1
    connect \D $272 [10:0]
    connect \CLK \clk [0]
    connect \Q \out_i
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:351"
  process $612
    assign $273 [11:0] \base [11:0]
    switch \mac_rx_rd_state [0]
      case 1'0
        switch \r_rdy$95 [0]
          case 1'1
            assign $273 [11:0] $143 [11:0]
        end
      case 1'1
    end
    switch \rst [0]
      case 1'1
        assign $273 [11:0] 12'000000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:351"
  cell $dff $613
    parameter \WIDTH 12
    parameter \CLK_POLARITY 1
    connect \D $273 [11:0]
    connect \CLK \clk [0]
    connect \Q \base
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:352"
  process $614
    assign $274 [10:0] \r_len [10:0]
    switch \mac_rx_rd_state [0]
      case 1'0
        switch \r_rdy$95 [0]
          case 1'1
            assign $274 [10:0] \r_data$97 [10:0]
        end
      case 1'1
    end
    switch \rst [0]
      case 1'1
        assign $274 [10:0] 11'00000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:352"
  cell $dff $615
    parameter \WIDTH 11
    parameter \CLK_POLARITY 1
    connect \D $274 [10:0]
    connect \CLK \clk [0]
    connect \Q \r_len
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:353"
  process $616
    assign $275 [0] \err_l [0]
    switch \mac_rx_rd_state [0]
      case 1'0
        switch \r_rdy$95 [0]
          case 1'1
            assign $275 [0] \r_data$97 [11]
        end
      case 1'1
    end
    switch \rst [0]
      case 1'1
        assign $275 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:353"
  cell $dff $617
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $275 [0]
    connect \CLK \clk [0]
    connect \Q \err_l
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:354"
  process $618
    assign $276 [10:0] \issue [10:0]
    switch \mac_rx_rd_state [0]
      case 1'0
        switch \r_rdy$95 [0]
          case 1'1
            assign $276 [10:0] 11'00000000000
        end
      case 1'1
        switch $144 [0]
          case 1'1
            assign $276 [10:0] $145 [10:0]
        end
    end
    switch \rst [0]
      case 1'1
        assign $276 [10:0] 11'00000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:354"
  cell $dff $619
    parameter \WIDTH 11
    parameter \CLK_POLARITY 1
    connect \D $276 [10:0]
    connect \CLK \clk [0]
    connect \Q \issue
  end

  attribute \src "/usr/lib/python3.12/contextlib.py:144"
  process $620
    assign $277 [0] \mac_rx_rd_state [0]
    switch \mac_rx_rd_state [0]
      case 1'0
        switch \r_rdy$95 [0]
          case 1'1
            assign $277 [0] 1'1
        end
      case 1'1
        switch $148 [0]
          case 1'1
            assign $277 [0] 1'0
        end
    end
    switch \rst [0]
      case 1'1
        assign $277 [0] 1'0
    end
  end

  attribute \src "/usr/lib/python3.12/contextlib.py:144"
  cell $dff $621
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $277 [0]
    connect \CLK \clk [0]
    connect \Q \mac_rx_rd_state
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:89"
  process $622
    assign \w_en [0] 1'0
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
        switch \e_r [15]
          case 1'1
            assign \w_en [0] 1'1
          case
        end
      case 3'001
      case 3'101
      case 3'110
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:81"
  process $623
    assign \pkt_w_en [0] 1'0
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
        switch \e_r [15]
          case 1'1
          case
            assign \pkt_w_en [0] 1'1
        end
      case 3'001
      case 3'101
      case 3'110
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:94"
  process $624
    assign \r_en [0] 1'0
    switch \mac_tx_fsm_state [2:0]
      case 3'000
        switch { $152 [0] \r_rdy [0] }
          case 2'-1
            assign \r_en [0] 1'1
          case 2'1-
        end
      case 3'010
      case 3'011
      case 3'100
      case 3'001
      case 3'101
      case 3'110
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:87"
  process $625
    assign \w_data [14:0] 15'000000000000000
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
        switch \e_r [15]
          case 1'1
            assign \w_data [14:0] \e_r [14:0]
          case
        end
      case 3'001
      case 3'101
      case 3'110
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:82"
  process $626
    assign \pkt_w_data [8:0] 9'000000000
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
        switch \e_r [15]
          case 1'1
          case
            assign \pkt_w_data [8:0] \e_r [8:0]
        end
      case 3'001
      case 3'101
      case 3'110
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:83"
  process $627
    assign \pkt_r_en [0] 1'0
    switch \mac_tx_fsm_state [2:0]
      case 3'000
      case 3'010
      case 3'011
      case 3'100
      case 3'001
      case 3'101
        assign \pkt_r_en [0] $153 [0]
      case 3'110
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:400"
  process $628
    assign \wp__en [0] 1'0
    switch { $156 [0] $155 [0] }
      case 2'-1
        assign \wp__en [0] 1'1
      case 2'1-
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:401"
  process $629
    assign \wp__addr [11:0] 12'000000000000
    switch { $156 [0] $155 [0] }
      case 2'-1
        assign \wp__addr [11:0] $158 [11:0]
      case 2'1-
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:402"
  process $630
    assign \wp__data [8:0] 9'000000000
    switch { $156 [0] $155 [0] }
      case 2'-1
        assign \wp__data [8:0] $160 [8:0]
      case 2'1-
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:94"
  process $631
    assign \r_en$110 [0] 1'0
    switch \mac_rx_rd_state [0]
      case 1'0
        switch \r_rdy$95 [0]
          case 1'1
            assign \r_en$110 [0] 1'1
        end
      case 1'1
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:89"
  process $632
    assign $278 [0] 1'0
    switch { $173 [0] $172 [0] }
      case 2'-1
      case 2'1-
        switch $178 [0]
          case 1'1
            assign $278 [0] 1'1
        end
    end
    switch \eth_rx_rst [0]
      case 1'1
        assign $278 [0] 1'0
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:89"
  cell $dff $633
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $278 [0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \w_en$111
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:326"
  process $634
    assign $279 [10:0] \w_idx [10:0]
    switch { $173 [0] $172 [0] }
      case 2'-1
        assign $279 [10:0] $174 [10:0]
      case 2'1-
        assign $279 [10:0] 11'00000000000
    end
    switch \eth_rx_rst [0]
      case 1'1
        assign $279 [10:0] 11'00000000000
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:326"
  cell $dff $635
    parameter \WIDTH 11
    parameter \CLK_POLARITY 1
    connect \D $279 [10:0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \w_idx
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:327"
  process $636
    assign $280 [0] \w_err [0]
    switch { $173 [0] $172 [0] }
      case 2'-1
        assign $280 [0] $175 [0]
      case 2'1-
        assign $280 [0] 1'0
    end
    switch \eth_rx_rst [0]
      case 1'1
        assign $280 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:327"
  cell $dff $637
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $280 [0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \w_err
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:328"
  process $638
    assign $281 [0] \drop [0]
    switch { $173 [0] $172 [0] }
      case 2'-1
        switch $176 [0]
          case 1'1
            assign $281 [0] 1'1
        end
      case 2'1-
        assign $281 [0] 1'0
    end
    switch \eth_rx_rst [0]
      case 1'1
        assign $281 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:328"
  cell $dff $639
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $281 [0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \drop
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:87"
  process $640
    assign $282 [12:0] \w_data$114 [12:0]
    switch { $173 [0] $172 [0] }
      case 2'-1
      case 2'1-
        switch $178 [0]
          case 1'1
            assign $282 [12:0] $182 [12:0]
        end
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:87"
  cell $dff $641
    parameter \WIDTH 13
    parameter \CLK_POLARITY 1
    connect \D $282 [12:0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \w_data$114
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:325"
  process $642
    assign $283 [0] \w_sel [0]
    switch { $173 [0] $172 [0] }
      case 2'-1
      case 2'1-
        assign $283 [0] $183 [0]
    end
    switch \eth_rx_rst [0]
      case 1'1
        assign $283 [0] 1'0
    end
  end

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:325"
  cell $dff $643
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $283 [0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \w_sel
  end

connect \dob { $203 [0] $202 [0] $201 [0] $200 [0] $199 [0] $198 [0] $197 [0] $196 [0] $195 [0] $194 [0] $193 [0] $192 [0] $191 [0] $190 [0] $189 [0] $188 [0] $187 [0] $186 [0] }
connect \rp__addr $161 [11:0]

end

attribute \generator "Amaranth"
attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:144"
module \fls_eth_mac_prim.desc

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:162"
  memory width 15 size 64 \storage

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:88"
  wire width 1 \w_rdy

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:141"
  attribute \init 7'0000000
  wire width 7 \level

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:90"
  attribute \init 7'0000000
  wire width 7 \w_level

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:95"
  attribute \init 7'0000000
  wire width 7 \r_level

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:401"
  attribute \init 6'000000
  wire width 6 \w_port__addr

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:165"
  attribute \init 6'000000
  wire width 6 \produce

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:87"
  wire width 15 \w_data

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:400"
  wire width 1 \w_port__en

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:240"
  attribute \init 6'000000
  wire width 6 \r_port__addr

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:166"
  attribute \init 6'000000
  wire width 6 \consume

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:241"
  wire width 15 \r_port__data

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 0  \eth_tx_clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 1  \eth_tx_rst

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:93"
  wire width 1 output 2  \r_rdy

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:241"
  wire width 15 output 3  \r_data

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:89"
  wire width 1 input 4  \w_en

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:94"
  wire width 1 input 5  \r_en

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:87"
  wire width 15 input 6  \w_port__data

  wire width 1 $1

  wire width 7 $2

  wire width 1 $3

  wire width 7 $4

  wire width 1 $5

  wire width 1 $6

  wire width 1 $7

  wire width 1 $8

  wire width 8 $9

  wire width 1 $10

  wire width 1 $11

  wire width 1 $12

  wire width 1 $13

  wire width 8 $14

  wire width 6 $15

  wire width 6 $16

  wire width 7 $17

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:153"
  cell $ne $18
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 7
    parameter \B_WIDTH 7
    parameter \Y_WIDTH 1
    connect \A \level [6:0]
    connect \B 7'1000000
    connect \Y \w_rdy
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:154"
  cell $ne $19
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 7
    parameter \B_WIDTH 0
    parameter \Y_WIDTH 1
    connect \A \level [6:0]
    connect \B {  }
    connect \Y \r_rdy
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:171"
  cell $and $20
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \w_en [0]
    connect \B \w_rdy [0]
    connect \Y \w_port__en
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:160"
  cell $and $21
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \w_rdy [0]
    connect \B \w_en [0]
    connect \Y $1
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:116"
  cell $add $22
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 6
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 7
    connect \A \w_port__addr [5:0]
    connect \B 1'1
    connect \Y $2
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:159"
  cell $and $23
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \r_rdy [0]
    connect \B \r_en [0]
    connect \Y $3
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:116"
  cell $add $24
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 6
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 7
    connect \A \r_port__addr [5:0]
    connect \B 1'1
    connect \Y $4
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:160"
  cell $and $25
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \w_rdy [0]
    connect \B \w_en [0]
    connect \Y $5
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:159"
  cell $and $26
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \r_rdy [0]
    connect \B \r_en [0]
    connect \Y $6
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:183"
  cell $not $27
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $6 [0]
    connect \Y $7
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:183"
  cell $and $28
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $5 [0]
    connect \B $7 [0]
    connect \Y $8
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:184"
  cell $add $29
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 7
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 8
    connect \A \level [6:0]
    connect \B 1'1
    connect \Y $9
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:159"
  cell $and $30
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \r_rdy [0]
    connect \B \r_en [0]
    connect \Y $10
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:160"
  cell $and $31
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \w_rdy [0]
    connect \B \w_en [0]
    connect \Y $11
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:185"
  cell $not $32
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $11 [0]
    connect \Y $12
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:185"
  cell $and $33
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $10 [0]
    connect \B $12 [0]
    connect \Y $13
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:186"
  cell $sub $34
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 7
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 8
    connect \A \level [6:0]
    connect \B 1'1
    connect \Y $14
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:162"
  cell $meminit_v2 $35
    parameter \MEMID "\\storage"
    parameter \ABITS 0
    parameter \WIDTH 15
    parameter \WORDS 64
    parameter \PRIORITY 0
    connect \ADDR {  }
    connect \DATA 960'000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000
    connect \EN 15'111111111111111
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:402"
  cell $memwr_v2 $36
    parameter \MEMID "\\storage"
    parameter \ABITS 6
    parameter \WIDTH 15
    parameter \CLK_ENABLE 1
    parameter \CLK_POLARITY 1
    parameter \PORTID 0
    parameter \PRIORITY_MASK 0
    connect \ADDR \w_port__addr [5:0]
    connect \DATA \w_port__data [14:0]
    connect \EN { \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] }
    connect \CLK \eth_tx_clk [0]
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:241"
  cell $memrd_v2 $37
    parameter \MEMID "\\storage"
    parameter \ABITS 6
    parameter \WIDTH 15
    parameter \TRANSPARENCY_MASK 1'0
    parameter \COLLISION_X_MASK 1'0
    parameter \ARST_VALUE 15'xxxxxxxxxxxxxxx
    parameter \SRST_VALUE 15'xxxxxxxxxxxxxxx
    parameter \INIT_VALUE 15'xxxxxxxxxxxxxxx
    parameter \CE_OVER_SRST 0
    parameter \CLK_ENABLE 0
    parameter \CLK_POLARITY 1
    connect \ADDR \r_port__addr [5:0]
    connect \DATA \r_data
    connect \ARST 1'0
    connect \SRST 1'0
    connect \EN 1'1
    connect \CLK 1'0
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:165"
  process $38
    assign $15 [5:0] \w_port__addr [5:0]
    switch $1 [0]
      case 1'1
        assign $15 [5:0] $2 [5:0]
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $15 [5:0] 6'000000
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:165"
  cell $dff $39
    parameter \WIDTH 6
    parameter \CLK_POLARITY 1
    connect \D $15 [5:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \w_port__addr
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:166"
  process $40
    assign $16 [5:0] \r_port__addr [5:0]
    switch $3 [0]
      case 1'1
        assign $16 [5:0] $4 [5:0]
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $16 [5:0] 6'000000
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:166"
  cell $dff $41
    parameter \WIDTH 6
    parameter \CLK_POLARITY 1
    connect \D $16 [5:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \r_port__addr
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:141"
  process $42
    assign $17 [6:0] \level [6:0]
    switch $8 [0]
      case 1'1
        assign $17 [6:0] $9 [6:0]
    end
    switch $13 [0]
      case 1'1
        assign $17 [6:0] $14 [6:0]
    end
    switch \eth_tx_rst [0]
      case 1'1
        assign $17 [6:0] 7'0000000
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:141"
  cell $dff $43
    parameter \WIDTH 7
    parameter \CLK_POLARITY 1
    connect \D $17 [6:0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \level
  end

connect \w_level \level [6:0]
connect \r_level \level [6:0]
connect \produce \w_port__addr [5:0]
connect \w_data \w_port__data [14:0]
connect \consume \r_port__addr [5:0]
connect \r_port__data \r_data [14:0]

end

attribute \generator "Amaranth"
attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:401"
module \fls_eth_mac_prim.desc_rx

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:458"
  memory width 13 size 4 \storage

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:418"
  wire width 3 \produce_w_nxt

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:417"
  attribute \init 3'000
  wire width 3 \produce_w_bin

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:424"
  wire width 3 \consume_r_nxt

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:423"
  attribute \init 3'000
  wire width 3 \consume_r_bin

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:443"
  wire width 3 \produce_r_bin

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:429"
  wire width 3 \produce_r_gry

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:446"
  wire width 1 \w_full

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:428"
  attribute \init 3'000
  wire width 3 \produce_w_gry

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:435"
  wire width 3 \consume_w_gry

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:447"
  wire width 1 \r_empty

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:434"
  attribute \init 3'000
  wire width 3 \consume_r_gry

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:95"
  wire width 3 \r_level

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:401"
  wire width 2 \w_port__addr

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:87"
  wire width 13 \w_data

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:400"
  wire width 1 \w_port__en

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:240"
  wire width 2 \r_port__addr

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:241"
  wire width 13 \r_port__data

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:239"
  wire width 1 \r_port__en

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:486"
  wire width 1 \r_rst

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:440"
  attribute \init 3'000
  wire width 3 \consume_w_bin

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:90"
  attribute \init 3'000
  wire width 3 \w_level

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:395"
  attribute \init 1'0
  wire width 1 \r_rst$31

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 0  \clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 1  \rst

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 2  \eth_rx_clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 3  \eth_rx_rst

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:88"
  wire width 1 output 4  \w_rdy

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:93"
  wire width 1 output 5  \r_rdy

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:241"
  wire width 13 output 6  \r_data

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:94"
  wire width 1 input 7  \r_en

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:89"
  wire width 1 input 8  \w_en

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:87"
  wire width 13 input 9  \w_port__data

  wire width 1 $1

  wire width 4 $2

  wire width 1 $3

  wire width 4 $4

  wire width 1 $5

  wire width 1 $6

  wire width 1 $7

  wire width 1 $8

  wire width 1 $9

  wire width 1 $10

  wire width 1 $11

  wire width 1 $12

  wire width 1 $13

  wire width 1 $14

  wire width 1 $15

  wire width 4 $16

  wire width 3 $17

  wire width 1 $18

  wire width 1 $19

  wire width 1 $20

  wire width 1 $21

  wire width 1 $22

  wire width 1 $23

  wire width 4 $24

  wire width 3 $25

  wire width 1 $26

  wire width 1 $27

  wire width 1 $28

  wire width 1 $29

  wire width 1 $30

  wire width 1 $31

  wire width 3 $32

  wire width 3 $33

  wire width 3 $34

  wire width 3 $35

  wire width 3 $36

  wire width 3 $37

  wire width 1 $38

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:430"
  cell \fls_eth_mac_prim.desc_rx.produce_cdc \produce_cdc
    connect \clk \clk [0]
    connect \rst \rst [0]
    connect \produce_w_gry \produce_w_gry [2:0]
    connect \stage1 \produce_r_gry [2:0]
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:436"
  cell \fls_eth_mac_prim.desc_rx.consume_cdc \consume_cdc
    connect \eth_rx_clk \eth_rx_clk [0]
    connect \eth_rx_rst \eth_rx_rst [0]
    connect \consume_r_gry \consume_r_gry [2:0]
    connect \stage1 \consume_w_gry [2:0]
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:489"
  cell \fls_eth_mac_prim.desc_rx.rst_cdc \rst_cdc
    connect \async_ff_clk \clk [0]
    connect \async_ff_rst \eth_rx_rst [0]
    connect \stage1 \r_rst [0]
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:413"
  cell $and $39
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \w_rdy [0]
    connect \B \w_en [0]
    connect \Y $1
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:419"
  cell $add $40
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 4
    connect \A \produce_w_bin [2:0]
    connect \B $1 [0]
    connect \Y $2
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:414"
  cell $and $41
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \r_rdy [0]
    connect \B \r_en [0]
    connect \Y $3
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:425"
  cell $add $42
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 4
    connect \A \consume_r_bin [2:0]
    connect \B $3 [0]
    connect \Y $4
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $43
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A 1'0
    connect \B \produce_r_gry [2]
    connect \Y $5
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $44
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $5 [0]
    connect \B \produce_r_gry [1]
    connect \Y $6
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $45
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $6 [0]
    connect \B \produce_r_gry [0]
    connect \Y $7
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $46
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A 1'0
    connect \B \produce_r_gry [2]
    connect \Y $8
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $47
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $8 [0]
    connect \B \produce_r_gry [1]
    connect \Y $9
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $48
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A 1'0
    connect \B \produce_r_gry [2]
    connect \Y $10
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:449"
  cell $ne $49
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \produce_w_gry [2]
    connect \B \consume_w_gry [2]
    connect \Y $11
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:450"
  cell $ne $50
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \produce_w_gry [1]
    connect \B \consume_w_gry [1]
    connect \Y $12
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:449"
  cell $and $51
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $11 [0]
    connect \B $12 [0]
    connect \Y $13
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:451"
  cell $eq $52
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \produce_w_gry [0]
    connect \B \consume_w_gry [0]
    connect \Y $14
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:449"
  cell $and $53
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $13 [0]
    connect \B $14 [0]
    connect \Y \w_full
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:452"
  cell $eq $54
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 1
    connect \A \consume_r_gry [2:0]
    connect \B \produce_r_gry [2:0]
    connect \Y $15
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:456"
  cell $sub $55
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 4
    connect \A { $10 [0] $9 [0] $7 [0] }
    connect \B \consume_r_bin [2:0]
    connect \Y $16
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:413"
  cell $and $56
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \w_rdy [0]
    connect \B \w_en [0]
    connect \Y \w_port__en
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:465"
  cell $not $57
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \w_full [0]
    connect \Y \w_rdy
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:471"
  cell $not $58
    parameter \A_SIGNED 0
    parameter \A_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A \r_empty [0]
    connect \Y \r_rdy
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:16"
  cell $xor $59
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 3
    connect \A $2 [2:0]
    connect \B { 1'0 $2 [2:1] }
    connect \Y $17
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $60
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A 1'0
    connect \B \consume_w_gry [2]
    connect \Y $18
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $61
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $18 [0]
    connect \B \consume_w_gry [1]
    connect \Y $19
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $62
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $19 [0]
    connect \B \consume_w_gry [0]
    connect \Y $20
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $63
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A 1'0
    connect \B \consume_w_gry [2]
    connect \Y $21
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $64
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $21 [0]
    connect \B \consume_w_gry [1]
    connect \Y $22
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $65
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A 1'0
    connect \B \consume_w_gry [2]
    connect \Y $23
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:455"
  cell $sub $66
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 4
    connect \A \produce_w_bin [2:0]
    connect \B \consume_w_bin [2:0]
    connect \Y $24
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:16"
  cell $xor $67
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 3
    parameter \B_WIDTH 3
    parameter \Y_WIDTH 3
    connect \A $4 [2:0]
    connect \B { 1'0 $4 [2:1] }
    connect \Y $25
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $68
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A 1'0
    connect \B \produce_r_gry [2]
    connect \Y $26
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $69
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $26 [0]
    connect \B \produce_r_gry [1]
    connect \Y $27
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $70
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $27 [0]
    connect \B \produce_r_gry [0]
    connect \Y $28
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $71
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A 1'0
    connect \B \produce_r_gry [2]
    connect \Y $29
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $72
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A $29 [0]
    connect \B \produce_r_gry [1]
    connect \Y $30
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:23"
  cell $xor $73
    parameter \A_SIGNED 0
    parameter \B_SIGNED 0
    parameter \A_WIDTH 1
    parameter \B_WIDTH 1
    parameter \Y_WIDTH 1
    connect \A 1'0
    connect \B \produce_r_gry [2]
    connect \Y $31
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:458"
  cell $meminit_v2 $74
    parameter \MEMID "\\storage"
    parameter \ABITS 0
    parameter \WIDTH 13
    parameter \WORDS 4
    parameter \PRIORITY 0
    connect \ADDR {  }
    connect \DATA 52'0000000000000000000000000000000000000000000000000000
    connect \EN 13'1111111111111
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:402"
  cell $memwr_v2 $75
    parameter \MEMID "\\storage"
    parameter \ABITS 2
    parameter \WIDTH 13
    parameter \CLK_ENABLE 1
    parameter \CLK_POLARITY 1
    parameter \PORTID 0
    parameter \PRIORITY_MASK 0
    connect \ADDR \produce_w_bin [1:0]
    connect \DATA \w_port__data [12:0]
    connect \EN { \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] \w_port__en [0] }
    connect \CLK \eth_rx_clk [0]
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/memory.py:241"
  cell $memrd_v2 $76
    parameter \MEMID "\\storage"
    parameter \ABITS 2
    parameter \WIDTH 13
    parameter \TRANSPARENCY_MASK 1'0
    parameter \COLLISION_X_MASK 1'0
    parameter \ARST_VALUE 13'xxxxxxxxxxxxx
    parameter \SRST_VALUE 13'xxxxxxxxxxxxx
    parameter \INIT_VALUE 13'xxxxxxxxxxxxx
    parameter \CE_OVER_SRST 0
    parameter \CLK_ENABLE 1
    parameter \CLK_POLARITY 1
    connect \ADDR $4 [1:0]
    connect \DATA \r_data
    connect \ARST 1'0
    connect \SRST 1'0
    connect \EN 1'1
    connect \CLK \clk [0]
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:447"
  process $77
    assign \r_empty [0] $15 [0]
    switch \r_rst [0]
      case 1'1
        assign \r_empty [0] 1'1
      case
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:417"
  process $78
    assign $32 [2:0] $2 [2:0]
    switch \eth_rx_rst [0]
      case 1'1
        assign $32 [2:0] 3'000
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:417"
  cell $dff $79
    parameter \WIDTH 3
    parameter \CLK_POLARITY 1
    connect \D $32 [2:0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \produce_w_bin
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:428"
  process $80
    assign $33 [2:0] $17 [2:0]
    switch \eth_rx_rst [0]
      case 1'1
        assign $33 [2:0] 3'000
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:428"
  cell $dff $81
    parameter \WIDTH 3
    parameter \CLK_POLARITY 1
    connect \D $33 [2:0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \produce_w_gry
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:440"
  process $82
    assign $34 [2:0] { $23 [0] $22 [0] $20 [0] }
    switch \eth_rx_rst [0]
      case 1'1
        assign $34 [2:0] 3'000
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:440"
  cell $dff $83
    parameter \WIDTH 3
    parameter \CLK_POLARITY 1
    connect \D $34 [2:0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \consume_w_bin
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:90"
  process $84
    assign $35 [2:0] $24 [2:0]
    switch \eth_rx_rst [0]
      case 1'1
        assign $35 [2:0] 3'000
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:90"
  cell $dff $85
    parameter \WIDTH 3
    parameter \CLK_POLARITY 1
    connect \D $35 [2:0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \w_level
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:423"
  process $86
    assign $36 [2:0] $4 [2:0]
    switch \r_rst [0]
      case 1'1
        assign $36 [2:0] { $31 [0] $30 [0] $28 [0] }
      case
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:423"
  cell $dff $87
    parameter \WIDTH 3
    parameter \CLK_POLARITY 1
    connect \D $36 [2:0]
    connect \CLK \clk [0]
    connect \Q \consume_r_bin
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:434"
  process $88
    assign $37 [2:0] $25 [2:0]
    switch \r_rst [0]
      case 1'1
        assign $37 [2:0] \produce_r_gry [2:0]
      case
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:434"
  cell $dff $89
    parameter \WIDTH 3
    parameter \CLK_POLARITY 1
    connect \D $37 [2:0]
    connect \CLK \clk [0]
    connect \Q \consume_r_gry
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:395"
  process $90
    assign $38 [0] \r_rst$31 [0]
    switch \r_rst [0]
      case 1'1
        assign $38 [0] 1'1
      case
        assign $38 [0] 1'0
    end
    switch \rst [0]
      case 1'1
        assign $38 [0] 1'0
    end
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:395"
  cell $dff $91
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D $38 [0]
    connect \CLK \clk [0]
    connect \Q \r_rst$31
  end

connect \produce_w_nxt $2 [2:0]
connect \consume_r_nxt $4 [2:0]
connect \produce_r_bin { $10 [0] $9 [0] $7 [0] }
connect \r_level $16 [2:0]
connect \w_port__addr \produce_w_bin [1:0]
connect \w_data \w_port__data [12:0]
connect \r_port__addr $4 [1:0]
connect \r_port__data \r_data [12:0]
connect \r_port__en 1'1

end

attribute \generator "Amaranth"
attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:101"
module \fls_eth_mac_prim.desc_rx.produce_cdc

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  attribute \init 3'000
  wire width 3 \stage0

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:429"
  attribute \init 3'000
  wire width 3 \produce_r_gry

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 0  \clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 1  \rst

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:428"
  wire width 3 input 2  \produce_w_gry

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:429"
  attribute \init 3'000
  wire width 3 output 3  \stage1

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  cell $dff $1
    parameter \WIDTH 3
    parameter \CLK_POLARITY 1
    connect \D \produce_w_gry [2:0]
    connect \CLK \clk [0]
    connect \Q \stage0
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  cell $dff $2
    parameter \WIDTH 3
    parameter \CLK_POLARITY 1
    connect \D \stage0 [2:0]
    connect \CLK \clk [0]
    connect \Q \stage1
  end

connect \produce_r_gry \stage1 [2:0]

end

attribute \generator "Amaranth"
attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:101"
module \fls_eth_mac_prim.desc_rx.consume_cdc

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  attribute \init 3'000
  wire width 3 \stage0

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:435"
  attribute \init 3'000
  wire width 3 \consume_w_gry

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 0  \eth_rx_clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 1  \eth_rx_rst

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:434"
  wire width 3 input 2  \consume_r_gry

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:435"
  attribute \init 3'000
  wire width 3 output 3  \stage1

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  cell $dff $1
    parameter \WIDTH 3
    parameter \CLK_POLARITY 1
    connect \D \consume_r_gry [2:0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \stage0
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  cell $dff $2
    parameter \WIDTH 3
    parameter \CLK_POLARITY 1
    connect \D \stage0 [2:0]
    connect \CLK \eth_rx_clk [0]
    connect \Q \stage1
  end

connect \consume_w_gry \stage1 [2:0]

end

attribute \generator "Amaranth"
attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:175"
module \fls_eth_mac_prim.desc_rx.rst_cdc

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:177"
  attribute \init 1'1
  wire width 1 \stage0

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 \eth_rx_rst

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 \clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:486"
  attribute \init 1'1
  wire width 1 \r_rst

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 0  \async_ff_clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 1  \async_ff_rst

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/fifo.py:486"
  attribute \init 1'1
  wire width 1 output 2  \stage1

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:177"
  cell $adff $1
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    parameter \ARST_POLARITY 1
    parameter \ARST_VALUE 1'1
    connect \D 1'0
    connect \CLK \async_ff_clk [0]
    connect \Q \stage0
    connect \ARST \async_ff_rst [0]
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:177"
  cell $adff $2
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    parameter \ARST_POLARITY 1
    parameter \ARST_VALUE 1'1
    connect \D \stage0 [0]
    connect \CLK \async_ff_clk [0]
    connect \Q \stage1
    connect \ARST \async_ff_rst [0]
  end

connect \eth_rx_rst \async_ff_rst [0]
connect \clk \async_ff_clk [0]
connect \r_rst \stage1 [0]

end

attribute \generator "Amaranth"
attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:101"
module \fls_eth_mac_prim.U$4

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  attribute \init 12'000000000000
  wire width 12 \stage0

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:165"
  attribute \init 12'000000000000
  wire width 12 \level_s

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 0  \clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 1  \rst

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:80"
  wire width 12 input 2  \pk_level

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:165"
  attribute \init 12'000000000000
  wire width 12 output 3  \stage1

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  cell $dff $1
    parameter \WIDTH 12
    parameter \CLK_POLARITY 1
    connect \D \pk_level [11:0]
    connect \CLK \clk [0]
    connect \Q \stage0
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  cell $dff $2
    parameter \WIDTH 12
    parameter \CLK_POLARITY 1
    connect \D \stage0 [11:0]
    connect \CLK \clk [0]
    connect \Q \stage1
  end

connect \level_s \stage1 [11:0]

end

attribute \generator "Amaranth"
attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:101"
module \fls_eth_mac_prim.U$5

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  attribute \init 1'0
  wire width 1 \stage0

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:171"
  attribute \init 1'0
  wire width 1 \ack_s

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 0  \clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 1  \rst

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:69"
  wire width 1 input 2  \cdc_ack_tog

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:171"
  attribute \init 1'0
  wire width 1 output 3  \stage1

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  cell $dff $1
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D \cdc_ack_tog [0]
    connect \CLK \clk [0]
    connect \Q \stage0
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  cell $dff $2
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D \stage0 [0]
    connect \CLK \clk [0]
    connect \Q \stage1
  end

connect \ack_s \stage1 [0]

end

attribute \generator "Amaranth"
attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:101"
module \fls_eth_mac_prim.U$6

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  attribute \init 1'0
  wire width 1 \stage0

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:220"
  attribute \init 1'0
  wire width 1 \req_s

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 0  \eth_tx_clk

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/hdl/_ir.py:283"
  wire width 1 input 1  \eth_tx_rst

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:150"
  wire width 1 input 2  \req_tog

  attribute \src "/work/fpga/fls_fpga/comms/eth_mac.py:220"
  attribute \init 1'0
  wire width 1 output 3  \stage1

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  cell $dff $1
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D \req_tog [0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \stage0
  end

  attribute \src "/usr/local/lib/python3.12/dist-packages/amaranth/lib/cdc.py:102"
  cell $dff $2
    parameter \WIDTH 1
    parameter \CLK_POLARITY 1
    connect \D \stage0 [0]
    connect \CLK \eth_tx_clk [0]
    connect \Q \stage1
  end

connect \req_s \stage1 [0]

end

