#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Time : 2026/12/8 11:59
@Author : 751363075@qq.com
@File : 加密.py
"""


def main(params):
    import json
    import hashlib
    import base64
    import urllib.parse
    # 1.将RequestData和ApiKey拼接
    request_data = {"LogisticCode": f"{params.get('logistic_code')}"}
    api_key = "d650e737-1adc-434f-b238-8dbade958fa7"
    combined_data = json.dumps(request_data) + api_key

    # 2.MD5加密并转换为16进制
    md5_hash = hashlib.md5(combined_data.encode("utf-8")).hexdigest()

    # 3.Base64编码
    base64_encoded = base64.b64encode(md5_hash.encode("utf-8")).decode("utf-8")

    # 4.URL编码
    url_encoded = urllib.parse.quote(base64_encoded)
    return {
        "RequestType": 8002,
        "EBusinessID": 1946102,
        "DataSign": url_encoded,
        "RequestData": urllib.parse.quote(json.dumps(request_data)),
    }
