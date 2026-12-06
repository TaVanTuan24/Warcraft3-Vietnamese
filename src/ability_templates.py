"""Readable Vietnamese templates for stock ability descriptions.

Each template keeps every protected token from the English source in order.
The composer supplies those tokens as positional arguments.
"""

TEMPLATES = {
    "ACah/Ubertip": "Hào quang tạo lá chắn sát thương cho đơn vị đồng minh gần đó. Lá chắn gây {0} sát thương đòn đánh của kẻ địch trở lại chính nó.",
    "ACam/Ubertip": "Tạo một lá chắn ngăn phép tác động lên đơn vị mục tiêu. |nKéo dài {0} giây.",
    "ACat/Ubertip": "Hào quang tăng {0} sát thương đòn đánh tầm xa cho đơn vị đồng minh gần đó.",
    "ACbf/Ubertip": "Phun một luồng băng hình nón vào đơn vị địch, gây {0} sát thương ban đầu và {1} sát thương mỗi giây trong {2} giây.",
    "ACbn/Ubertip": "Biến một đơn vị không phải cỗ máy thành linh thể và giảm tốc độ di chuyển {0} trong {1} giây. Sinh vật linh thể không thể tấn công, nhưng có thể thi triển phép, và một số phép đánh vào chúng sẽ mạnh hơn.",
    "ACce/Ubertip": "Đòn đánh mạnh đến mức {0} sát thương xuyên qua các kẻ địch gần đơn vị bị đánh chính.",
    "ACch/Ubertip": "Chiếm quyền điều khiển một đơn vị địch. |nMê Hoặc không dùng được lên tướng hoặc quái trên cấp {0}.",
    "ACcl/Ubertip": "Phóng một tia sét nảy tối đa {0} lần, gây {1} sát thương lên mục tiêu chính. Mỗi lần nảy gây ít sát thương hơn.",
    "ACcr/Ubertip": "Giảm tốc độ di chuyển {0}, tốc độ đánh {1} và sát thương {2} của một đơn vị địch. |nKéo dài {3} giây.",
    "ACcs/Ubertip": "Nguyền một đơn vị địch, khiến nó có {0} cơ hội trượt đòn. |nKéo dài {1} giây.",
    "ACcy/Ubertip": "Hất một đơn vị địch không phải cỗ máy lên không trung, khiến nó không thể di chuyển, tấn công hoặc thi triển phép, đồng thời ngăn đơn vị khác tấn công hoặc thi triển phép lên nó. |nKéo dài {0} giây.",
    "ACd2/Ubertip": "Xua hiệu ứng có lợi khỏi đơn vị địch và hiệu ứng bất lợi khỏi đơn vị đồng minh. |n|cffffcc00Gây {0} sát thương lên đơn vị được triệu hồi.|r",
    "ACdc/Ubertip": "Một luồng tử khí hồi {0} sinh lực cho đơn vị Tử Linh đồng minh, hoặc gây một nửa lượng đó cho đơn vị địch còn sống.",
    "ACde/Ubertip": "Nuốt mọi hiệu ứng phép trên các đơn vị trong vùng. Mỗi đơn vị bị nuốt phép hồi cho người thi triển {0} sinh lực và {1} năng lượng. |n|cffffcc00Gây {2} sát thương lên đơn vị được triệu hồi.|r",
    "ACdm/Ubertip": "Xua hiệu ứng có lợi khỏi đơn vị địch và hiệu ứng bất lợi khỏi đơn vị đồng minh. |n|cffffcc00Gây {0} sát thương lên đơn vị được triệu hồi.|r",
    "ACdr/Ubertip": "Rút {0} sinh lực mỗi giây từ một đơn vị địch và chuyển cho người thi triển. |nKéo dài {1} giây.",
    "ACds/Ubertip": "Một lá chắn không thể xuyên phá bao quanh đơn vị này, bảo vệ nó khỏi mọi sát thương và phép trong {0} giây.",
    "ACen/Ubertip": "Trói một đơn vị địch xuống đất, khiến nó không thể di chuyển trong {0} giây. Đơn vị trên không bị trói có thể bị tấn công như đơn vị mặt đất.",
}
